"""Models for the frozen temporal competition; no external/pretrained data."""
from __future__ import annotations

import warnings
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

K = 13
SEEDS = (2026, 2027, 2028)
GRIDS = {
    'Ordered Logit': [{'alpha':a} for a in (0.001,0.01,0.1)],
    'XGBoost': [dict(max_depth=1,n_estimators=200,reg_lambda=10,min_child_weight=10),
                dict(max_depth=2,n_estimators=200,reg_lambda=10,min_child_weight=5),
                dict(max_depth=3,n_estimators=250,reg_lambda=20,min_child_weight=10)],
    'MLP': [dict(hidden_layer_sizes=(16,),alpha=1.0),
            dict(hidden_layer_sizes=(16,),alpha=10.0),
            dict(hidden_layer_sizes=(32,16),alpha=10.0)],
}
HISTORY_NUMERIC = ['prev','prev_age','history_count','entity_prev_mean']
CATEGORICAL = ['entity','agency','sector','prev_label','prev2_label','season']


def transform(train, test, finance):
    numeric = HISTORY_NUMERIC + ([c for c in train if c.startswith('fin_')] if finance else [])
    preprocess = ColumnTransformer([
        ('numbers',make_pipeline(SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True),
                                 StandardScaler()),numeric),
        ('categories',OneHotEncoder(handle_unknown='ignore',sparse_output=False),CATEGORICAL)])
    a = preprocess.fit_transform(train)
    b = preprocess.transform(test)
    # Same fold-local preprocessing and clipping for every learned family.
    return np.clip(a,-8,8), np.clip(b,-8,8)


class PenalizedOrderedLogit:
    """Cumulative logistic likelihood with monotone thresholds and L2 coefficients.

    No intercept: threshold location provides it. Categorical effects are ridge
    regularized, not a fitted random-effects/Bayesian hierarchical model.
    """
    def __init__(self, alpha=0.01, n_classes=K):
        self.alpha, self.n_classes = alpha,n_classes

    def unpack(self, params, p):
        beta = params[:p]
        raw = params[p:]
        theta = np.r_[raw[0],raw[0]+np.cumsum(np.logaddexp(0,raw[1:])+1e-5)]
        return beta,theta

    def objective(self, params, X, y):
        n,p = X.shape
        beta,theta = self.unpack(params,p)
        eta = X@beta
        upper_mask,lower_mask = y<self.n_classes-1,y>0
        upper,lower = np.ones(n),np.zeros(n)
        upper[upper_mask] = expit(theta[y[upper_mask]]-eta[upper_mask])
        lower[lower_mask] = expit(theta[y[lower_mask]-1]-eta[lower_mask])
        probs = np.maximum(upper-lower,1e-15)
        du,dl = upper*(1-upper),lower*(1-lower)
        loss = -np.log(probs).mean()+0.5*self.alpha*(beta@beta)+0.5e-5*(theta@theta)
        gbeta = X.T@((du-dl)/probs)/n+self.alpha*beta
        gtheta = np.zeros(len(theta))
        np.add.at(gtheta,y[upper_mask],-du[upper_mask]/probs[upper_mask]/n)
        np.add.at(gtheta,y[lower_mask]-1,dl[lower_mask]/probs[lower_mask]/n)
        gtheta += 1e-5*theta
        raw = params[p:]
        graw = np.r_[gtheta.sum(),np.cumsum(gtheta[::-1])[::-1][1:]*expit(raw[1:])]
        return loss,np.r_[gbeta,graw]

    def fit(self,X,y):
        counts = np.bincount(y,minlength=self.n_classes)+0.5
        cumulative = np.cumsum(counts)[:-1]/counts.sum()
        theta = np.log(cumulative/(1-cumulative))
        initial = np.r_[np.zeros(X.shape[1]),theta[0],np.log(np.expm1(np.diff(theta)))]
        result = minimize(self.objective,initial,args=(X,y),jac=True,method='L-BFGS-B',
                          bounds=[(-30,30)]*X.shape[1]+[(-20,20)]+[(-10,10)]*(self.n_classes-2),
                          options=dict(maxiter=800,ftol=1e-10,gtol=1e-6))
        self.beta_,self.theta_ = self.unpack(result.x,X.shape[1])
        self.success_,self.message_ = bool(result.success),str(result.message)
        self.iterations_ = result.nit
        return self

    def predict_proba(self,X):
        cum = expit(self.theta_[None,:]-(X@self.beta_)[:,None])
        return np.diff(np.column_stack([np.zeros(len(X)),cum,np.ones(len(X))]),axis=1)


def predict(name, config, X, y, test):
    diagnostics = []
    classes = np.unique(y)
    if len(classes)==1:
        probs=np.zeros((len(test),K));probs[:,classes[0]]=1
        return probs,['Single training class: constant prediction']
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter('always')
        if name=='Ordered Logit':
            model=PenalizedOrderedLogit(**config).fit(X,y)
            probs=model.predict_proba(test)
            if not model.success_:
                diagnostics.append(f'Ordered Logit optimizer: {model.message_}; iterations={model.iterations_}')
        elif name=='XGBoost':
            model=XGBClassifier(**config,objective='multi:softprob',num_class=len(classes),
                                learning_rate=0.05,subsample=0.85,colsample_bytree=0.85,
                                random_state=SEEDS[0],n_jobs=1,tree_method='hist',eval_metric='mlogloss')
            model.fit(X,np.searchsorted(classes,y))
            probs=np.zeros((len(test),K));probs[:,classes]=model.predict_proba(test)
        elif name=='MLP':
            probs=np.zeros((len(test),K))
            for seed in SEEDS:
                model=MLPClassifier(**config,random_state=seed,solver='lbfgs',max_iter=400,
                                    max_fun=20000,tol=1e-5)
                model.fit(X,y)
                probs[:,model.classes_]+=model.predict_proba(test)/len(SEEDS)
        else:
            raise ValueError(name)
        diagnostics += sorted(set(str(w.message) for w in captured))
    if not np.isfinite(probs).all() or probs.min() < -1e-10:
        raise ValueError(f'Invalid probabilities: {name}')
    probs=np.maximum(probs,0)
    probs/=probs.sum(axis=1,keepdims=True)
    return probs,diagnostics
