"""
Standardised JSON response helpers.
Every API response uses one of these factories so the shape is consistent.
"""
from flask import jsonify


def success(data: dict | None = None, message: str = "OK", status: int = 200):
    payload = {"success": True, "message": message}
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status


def error(message: str, errors: dict | None = None, status: int = 400):
    payload = {"success": False, "message": message}
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status