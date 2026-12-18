# -*- coding: utf-8 -*-
"""Thành phần dùng chung giữa C2 server và agent: token, hằng số, tiện ích.

Token đọc từ biến môi trường PIVOT_TOKEN; không có giá trị mặc định cứng —
cả server lẫn agent đều phải được cấp token từ ngoài.
"""
from __future__ import annotations

import base64
import os

TOKEN = os.environ.get("PIVOT_TOKEN", "")
CHUNK = 32 * 1024


def b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def b64d(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"))
