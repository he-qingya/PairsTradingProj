"""PCA fingerprints and clustering (B2 Steps 2 and 3).

For one formation window:
  1. keep ETFs with a full price history in the window,
  2. turn prices into daily returns and standardise each ETF (mean 0, std 1),
  3. run PCA; each ETF's loadings on the components are its "fingerprint",
  4. cluster the fingerprints. OPTICS is the main method; DBSCAN and k-means are
     run only to compare against it.

Cluster label -1 means "noise": the ETF fits no group and is never paired by the
ml method.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.cluster import DBSCAN, OPTICS, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

SETTINGS_PATH = Path(__file__).resolve().parent / "settings.yaml"


def load_settings(path: str | Path = SETTINGS_PATH) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def formation_returns(close_formation: pd.DataFrame) -> pd.DataFrame:
    """Daily % returns of the ETFs that have every price in the window."""
    full = close_formation.loc[:, close_formation.notna().all()]
    full = full[sorted(full.columns)]
    return full.pct_change().iloc[1:]


def pca_fingerprints(returns: pd.DataFrame, settings: dict | None = None):
    """Return (fingerprints, explained_variance_ratio).

    fingerprints: one row per ETF, one column per component (PC1..PCk).
    """
    settings = settings or load_settings()
    p = settings["pca"]
    x = returns.to_numpy()
    if p["standardise_returns"]:
        x = StandardScaler().fit_transform(x)
    pca = PCA(n_components=p["n_components"], random_state=0)
    pca.fit(x)  # samples = days, features = ETFs
    loadings = pca.components_.T  # (n_etfs, k)
    if p["standardise_loadings"]:
        loadings = StandardScaler().fit_transform(loadings)
    cols = [f"PC{i + 1}" for i in range(loadings.shape[1])]
    fp = pd.DataFrame(loadings, index=returns.columns, columns=cols)
    return fp, pca.explained_variance_ratio_


def cluster_optics(fp: pd.DataFrame, settings: dict | None = None) -> pd.Series:
    s = (settings or load_settings())["clustering"]["optics"]
    labels = OPTICS(min_samples=s["min_samples"], xi=s["xi"], metric=s["metric"]).fit_predict(fp.to_numpy())
    return pd.Series(labels, index=fp.index, name="cluster_id")


def dbscan_eps(fp: pd.DataFrame, min_samples: int, quantile: float) -> float:
    """eps for DBSCAN: a quantile of each ETF's distance to its k-th nearest neighbour."""
    nn = NearestNeighbors(n_neighbors=min_samples + 1).fit(fp.to_numpy())
    dist, _ = nn.kneighbors(fp.to_numpy())
    return float(np.quantile(dist[:, -1], quantile))


def cluster_dbscan(fp: pd.DataFrame, settings: dict | None = None) -> pd.Series:
    s = (settings or load_settings())["clustering"]["dbscan"]
    eps = dbscan_eps(fp, s["min_samples"], s["eps_quantile"])
    labels = DBSCAN(eps=eps, min_samples=s["min_samples"]).fit_predict(fp.to_numpy())
    return pd.Series(labels, index=fp.index, name="cluster_id")


def cluster_kmeans(fp: pd.DataFrame, settings: dict | None = None) -> pd.Series:
    s = (settings or load_settings())["clustering"]["kmeans"]
    labels = KMeans(n_clusters=s["n_clusters"], random_state=s["random_state"],
                    n_init=s["n_init"]).fit_predict(fp.to_numpy())
    return pd.Series(labels, index=fp.index, name="cluster_id")


CLUSTERERS = {"optics": cluster_optics, "dbscan": cluster_dbscan, "kmeans": cluster_kmeans}


def same_cluster_pairs(labels: pd.Series) -> set[tuple[str, str]]:
    """Every (etf1, etf2) pair, alphabetical, whose two ETFs share a non-noise cluster."""
    pairs = set()
    for cid, members in labels[labels >= 0].groupby(labels[labels >= 0]):
        names = sorted(members.index)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                pairs.add((a, b))
    return pairs


def cluster_summary(fp: pd.DataFrame, labels: pd.Series) -> dict:
    """Numbers for the clustering comparison table."""
    clustered = labels[labels >= 0]
    n_clusters = int(clustered.nunique())
    sizes = clustered.value_counts()
    sil = np.nan
    if n_clusters >= 2 and len(clustered) > n_clusters:
        sil = float(silhouette_score(fp.loc[clustered.index].to_numpy(), clustered.to_numpy()))
    return {
        "n_etfs": int(len(labels)),
        "n_clusters": n_clusters,
        "n_noise": int((labels < 0).sum()),
        "largest_cluster": int(sizes.max()) if len(sizes) else 0,
        "n_candidate_pairs": len(same_cluster_pairs(labels)),
        "silhouette": sil,
    }
