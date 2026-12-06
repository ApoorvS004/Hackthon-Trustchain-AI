from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .data_gen import generate
from .schemas import FIELDS


class RiskModel:
    def __init__(self, cases=None):
        cases = cases or generate()
        X = [[c["truth"][f] for f in FIELDS] for c in cases]
        y = [int(c["defaulted"]) for c in cases]
        self.means = {f: sum(row[i] for row in X) / len(X) for i, f in enumerate(FIELDS)}
        self.clf = make_pipeline(StandardScaler(), LogisticRegression()).fit(X, y)

    def p_default(self, values):
        row = [values.get(f, self.means[f]) for f in FIELDS]  # impute missing with the mean
        return float(self.clf.predict_proba([row])[0][1])
