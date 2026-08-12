# -*- coding: utf-8 -*-
"""微多普勒目标识别：数据集/划分/标准化 + 纯 NumPy MLP 冒烟测试。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.recognition import MLP, SoftmaxRegression, accuracy, confusion_matrix
from src.recognition_data import (
    generate_dataset, standardize, train_test_split,
)


def test_dataset_split_standardize():
    X, y, meta = generate_dataset(30, seed=3)
    assert X.shape == (90, 7)
    assert y.shape == (90,)
    assert set(np.unique(y)) == {0, 1, 2}
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=1)
    assert len(Xtr) + len(Xte) == 90
    Xs, Xts, _ = standardize(Xtr, Xte)
    assert abs(Xs.mean()) < 1e-10
    assert abs(Xs.std(axis=0) - 1.0).max() < 1e-6


def test_mlp_classifies_blade_count():
    X, y, _ = generate_dataset(50, seed=0)
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.25, seed=2)
    Xtr, Xte, _ = standardize(Xtr, Xte)
    model = MLP(3, hidden=32, lr=0.08, epochs=200, batch=32,
                seed=0).fit(Xtr, ytr, Xte, yte)
    acc = accuracy(yte, model.predict(Xte))
    assert acc >= 0.80, acc
    cm = confusion_matrix(yte, model.predict(Xte), 3)
    assert cm.sum() == len(yte)


def test_softmax_baseline():
    X, y, _ = generate_dataset(40, seed=1)
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.25, seed=2)
    Xtr, Xte, _ = standardize(Xtr, Xte)
    model = SoftmaxRegression(3, lr=0.3, epochs=200, batch=32,
                              seed=0).fit(Xtr, ytr)
    assert accuracy(yte, model.predict(Xte)) >= 0.80


if __name__ == "__main__":
    test_dataset_split_standardize()
    test_mlp_classifies_blade_count()
    test_softmax_baseline()
    print("recognition tests passed")
