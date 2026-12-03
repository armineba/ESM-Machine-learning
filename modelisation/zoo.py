"""Le catalogue des modèles : seize modèles de régression en cinq familles, plus deux repères sans modèle.

Chaque entrée : identifiant -> (nom affiché, famille, fabrique, grille de réglages).
La fabrique reçoit la liste des colonnes d'entrée et les réglages, et rend un estimateur scikit-learn.
Les réglages sont choisis sur la validation (erreur absolue moyenne, chaque puits pesant autant).
"""
import itertools
import numpy as np
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import (ExtraTreesRegressor, GradientBoostingRegressor, HistGradientBoostingRegressor,
                              RandomForestRegressor)
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
from sklearn.linear_model import ElasticNet, HuberRegressor, LinearRegression, Ridge
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import PolynomialFeatures, SplineTransformer, StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor


def continues(cols):
    return [c for c in cols if not c.startswith(('vide_', 'est_'))]


def sans_redondance(cols):
    """dP_ligne = DPp + Pi_FLP : redondance exacte. Les modèles à coefficients ou à distances n'en gardent que deux."""
    return [c for c in cols if not (c == 'dP_ligne' and 'DPp' in cols and 'Pi_FLP' in cols)]


def colonnes(cols, etape=None, reduire=True):
    use = sans_redondance(cols) if reduire else list(cols)
    cont = continues(use); binaires = [c for c in use if c not in cont]
    return ColumnTransformer([('continues', etape if etape is not None else StandardScaler(), cont), ('binaires', 'passthrough', binaires)])


def cible_reduite(modele):
    return TransformedTargetRegressor(regressor=modele, transformer=StandardScaler())


class ProcessusGaussien(BaseEstimator, RegressorMixin):
    """Processus gaussien (noyau RBF + bruit) appris sur un sous-échantillon : le coût croît comme le cube du nombre de jours."""

    def __init__(self, n_max=900, graine=0):
        self.n_max, self.graine = n_max, graine

    def fit(self, X, y):
        X, y = np.asarray(X, float), np.asarray(y, float)
        if len(X) > self.n_max:
            i = np.random.default_rng(self.graine).choice(len(X), self.n_max, replace=False); X, y = X[i], y[i]
        noyau = ConstantKernel(1.0, (1e-2, 1e2)) * RBF(1.0, (1e-1, 1e2)) + WhiteKernel(0.1, (1e-4, 1e1))
        self.gp_ = GaussianProcessRegressor(noyau, normalize_y=True, random_state=self.graine).fit(X, y)
        return self

    def predict(self, X):
        return self.gp_.predict(np.asarray(X, float))


def _poly(cols, alpha):
    return make_pipeline(colonnes(cols, Pipeline([('s', StandardScaler()), ('p', PolynomialFeatures(2, include_bias=False))])), Ridge(alpha=alpha))


def _splines(cols, n_knots, alpha):
    return make_pipeline(colonnes(cols, SplineTransformer(n_knots=n_knots, degree=3, knots='quantile', extrapolation='linear')), Ridge(alpha=alpha))


CATALOGUE = {
    'lineaire': ('Régression linéaire', 'linéaire', lambda c: make_pipeline(colonnes(c), LinearRegression()), {}),
    'ridge': ('Ridge', 'linéaire', lambda c, alpha: make_pipeline(colonnes(c), Ridge(alpha=alpha)),
              dict(alpha=[0.01, 0.1, 1, 10, 100, 1000])),
    'elastic': ('Elastic Net', 'linéaire', lambda c, alpha, l1_ratio: make_pipeline(colonnes(c), ElasticNet(alpha=alpha, l1_ratio=l1_ratio, max_iter=20000)),
                dict(alpha=[0.01, 0.1, 1], l1_ratio=[0.2, 0.8])),
    'huber': ('Huber (robuste)', 'linéaire', lambda c, epsilon, alpha: make_pipeline(colonnes(c), HuberRegressor(epsilon=epsilon, alpha=alpha, max_iter=2000)),
              dict(epsilon=[1.35, 2.0], alpha=[0.001, 1, 100])),
    'poly2': ('Polynomiale, degré 2', 'linéaire', _poly, dict(alpha=[0.1, 1, 10, 100, 1000])),
    'splines': ('Splines additives', 'linéaire', _splines, dict(n_knots=[4, 6, 10], alpha=[0.1, 1, 10, 100])),
    'knn': ('k plus proches voisins', 'voisinage', lambda c, n_neighbors, weights: make_pipeline(colonnes(c), KNeighborsRegressor(n_neighbors=n_neighbors, weights=weights)),
            dict(n_neighbors=[3, 5, 10, 20, 40], weights=['uniform', 'distance'])),
    'svr': ('SVR, noyau RBF', 'voisinage', lambda c, C, epsilon, gamma: make_pipeline(colonnes(c), cible_reduite(SVR(C=C, epsilon=epsilon, gamma=gamma))),
            dict(C=[1, 10, 100], epsilon=[0.01, 0.05, 0.2], gamma=['scale', 0.3])),
    'gp': ('Processus gaussien', 'voisinage', lambda c: make_pipeline(colonnes(c), ProcessusGaussien()), {}),
    'arbre': ('Arbre de décision', 'arbres', lambda c, max_depth, min_samples_leaf: DecisionTreeRegressor(max_depth=max_depth, min_samples_leaf=min_samples_leaf, random_state=0),
              dict(max_depth=[3, 5, 8, None], min_samples_leaf=[5, 20, 50])),
    'foret': ('Forêt aléatoire', 'arbres', lambda c, min_samples_leaf, max_features: RandomForestRegressor(300, min_samples_leaf=min_samples_leaf, max_features=max_features, random_state=0, n_jobs=1),
              dict(min_samples_leaf=[1, 5, 20], max_features=[0.5, 1.0])),
    'extra': ('Extra-Trees', 'arbres', lambda c, min_samples_leaf, max_features: ExtraTreesRegressor(300, min_samples_leaf=min_samples_leaf, max_features=max_features, random_state=0, n_jobs=1),
              dict(min_samples_leaf=[1, 5, 20], max_features=[0.5, 1.0])),
    'gbm': ('Gradient boosting', 'arbres', lambda c, max_depth, n_estimators: GradientBoostingRegressor(loss='huber', n_estimators=n_estimators, learning_rate=0.05, max_depth=max_depth, subsample=0.8, random_state=0),
            dict(max_depth=[2, 3, 5], n_estimators=[100, 300])),
    'hgb': ('Boosting par histogrammes', 'arbres', lambda c, max_depth, max_iter: HistGradientBoostingRegressor(max_iter=max_iter, learning_rate=0.05, max_depth=max_depth, min_samples_leaf=20, l2_regularization=1.0, random_state=0),
            dict(max_depth=[2, 4, 8], max_iter=[100, 300, 1000])),
    'mlp': ('Réseau de neurones', 'réseau', lambda c, hidden_layer_sizes, alpha: make_pipeline(colonnes(c), cible_reduite(MLPRegressor(hidden_layer_sizes=hidden_layer_sizes, alpha=alpha, solver='lbfgs', max_iter=3000, random_state=0))),
            dict(hidden_layer_sizes=[(16,), (32, 16)], alpha=[0.001, 0.1, 1])),
}
REPERES = {'constante': ('Constante par installation', 'repère'), 'voisin': ('Jour connu le plus proche', 'repère')}
MELANGE = ('melange', 'Mélange linéaire + arbres', 'mélange')
ORDRE = ['constante', 'voisin'] + list(CATALOGUE) + ['melange']


def reglages_possibles(ident):
    grille = CATALOGUE[ident][3]
    return [dict(zip(grille, v)) for v in itertools.product(*grille.values())] if grille else [{}]


def fabriquer(ident, cols, reglages):
    return CATALOGUE[ident][2](list(cols), **reglages)


def nom(ident):
    return CATALOGUE[ident][0] if ident in CATALOGUE else REPERES[ident][0] if ident in REPERES else MELANGE[1]


def famille(ident):
    return CATALOGUE[ident][1] if ident in CATALOGUE else REPERES[ident][1] if ident in REPERES else MELANGE[2]
