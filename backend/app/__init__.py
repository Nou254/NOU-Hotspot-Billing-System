"""ASGI package shim.

The application code lives in ``backend/src/nou``. This package exists so the
documented command works from ``backend/`` with no extra flags:

    uvicorn app.main:app --reload
"""
