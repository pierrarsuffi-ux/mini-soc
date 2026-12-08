"""Détecte les connexions anormales avec Isolation Forest, sans utiliser les labels."""

from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, precision_score, recall_score

from model import load_features


def main():
    X, y = load_features()

    model = IsolationForest(random_state=42)
    model.fit(X)
    predictions = model.predict(X)
    y_pred = [1 if p == -1 else 0 for p in predictions]

    print(f"Connexions analysées : {len(X)}, alertes levées : {sum(y_pred)}")
    print(f"Précision : {precision_score(y, y_pred):.2f}")
    print(f"Rappel    : {recall_score(y, y_pred):.2f}")
    print("Matrice de confusion :")
    print(confusion_matrix(y, y_pred))


if __name__ == "__main__":
    main()