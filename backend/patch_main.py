from pathlib import Path

p = Path("src/nou/app/main.py")
s = p.read_text()

# --- Fix 1: _ensure_nou_platform_role async ---
old1 = """def _ensure_nou_platform_role() -> None:
    \"\"\"Grant the platform role on the shared ``public`` schema once at startup.

    The role is a database object; applying it on every worker import would be
    noisy, so it is done here, exactly once per process, guarded by a marker
    table. ``shared_session()`` already performs this role grant per-connection,
    so this call is a no-op once the migration has run.
    """
    settings = get_settings()
    if settings.environment is not Environment.LOCAL:
        return
    if os.environ.get("NOU_BILLER_IGNORE_ROLE") == "1":
        logger.info("nou_platform role bootstrap skipped (NOU_BILLER_IGNORE_ROLE=1)")
        return
    engine = get_engine()
    try:
        with engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_roles WHERE rolname = :name")
            ).fetchone()
            if exists is None:
                conn.execute(
                    text(
                        "CREATE ROLE nou_app_platform WITH LOGIN "
                        "NOSUPERUSER NOCREATEDB NOCREATEROLE NOSESSION"
                    )
                )
                conn.commit()
                logger.info("created database role nou_app_platform")
    except Exception as e:  # pragma: no cover - best effort for local dev
        logger.warning("could not ensure nou_app_platform role: %s", e)
"""
new1 = """async def _ensure_nou_platform_role() -> None:
    \"\"\"Grant the platform role on the shared ``public`` schema once at startup.

    The role is a database object; applying it on every worker import would be
    noisy, so it is done here, exactly once per process, guarded by a marker
    table. ``shared_session()`` already performs this role grant per-connection,
    so this call is a no-op once the migration has run.
    """
    settings = get_settings()
    if settings.environment is not Environment.LOCAL:
        return
    if os.environ.get("NOU_BILLER_IGNORE_ROLE") == "1":
        logger.info("nou_platform role bootstrap skipped (NOU_BILLER_IGNORE_ROLE=1)")
        return
    engine = get_engine()
    async with engine.connect() as conn:
        exists = await conn.execute(
            text("SELECT 1 FROM pg_roles WHERE rolname = :name")
        ).first()
        if exists is None:
            await conn.execute(
                text(
                    "CREATE ROLE nou_app_platform WITH LOGIN "
                    "NOSUPERUSER NOCREATEDB NOCREATEROLE NOSESSION"
                )
            )
            await conn.commit()
            logger.info("created database role nou_app_platform")
"""
assert old1 in s, "old1 missing"
s = s.replace(old1, new1)

# --- Fix 2: _init_superadmin async ---
old2 = """def _init_superadmin() -> None:
    \"\"\"Seed the platform superadmin account on first boot in local dev only.

    N.O.U. staff are global (no tenant), so this account is written straight
    into ``public.nou_staff``. The value is produced by
    :func:`nou.core.security.passwords.hash_password`, so the plaintext never
    touches the database.
    """
    settings = get_settings()
    if settings.environment is not Environment.LOCAL:
        return
    if os.environ.get("NOU_BILLER_SUPERADMIN") != "1":
        return
    admin_email = os.environ.get("NOU_BILLER_SUPERADMIN_EMAIL", "admin@nouhb.ke")
    admin_password = os.environ.get("NOU_BILLER_SUPERADMIN_PASSWORD", "Demo1234!")
    admin_name = os.environ.get("NOU_BILLER_SUPERADMIN_NAME", "Platform Admin")
    admin_role = os.environ.get("NOU_BILLER_SUPERADMIN_ROLE", "nou_superadmin")
    engine = get_engine()
    factory = async_sessionmaker(bind=engine, expire_on_commit=False)
    try:
        async with factory() as session:
            async with session.begin():
                row = await session.execute(
                    text(
                        "SELECT 1 FROM public.nou_staff "
                        "WHERE lower(email) = lower(:email)"
                    ),
                    {"email": admin_email},
                )
                if row.first() is not None:
                    logger.info("superadmin already exists: %s", admin_email)
                    return
                password_hash = hash_password(admin_password)
                session.execute(
                    text(
                        """
                        INSERT INTO public.nou_staff (
                            id, email, name, role, password_hash, mfa_secret_enc,
                            mfa_enrolled, is_active, last_login_at
                        ) VALUES (
                            :id, :email, :name, :role, :password_hash, NULL, false,
                            true, NULL
                        )
                        """
                    ),
                    {
                        "id": uuid.uuid4(),
                        "email": admin_email,
                        "name": admin_name,
                        "role": admin_role,
                        "password_hash": password_hash,
                    },
                )
        logger.info("seeded N.O.U. superadmin %s/%s", admin_email, admin_role)
    except Exception as e:  # pragma: no cover - best effort for local dev
        logger.error("superadmin bootstrap failed: %s", e)
        raise
"""
new2 = """async def _init_superadmin() -> None:
    \"\"\"Seed the platform superadmin account on first boot in local dev only.

    N.O.U. staff are global (no tenant), so this account is written straight
    into ``public.nou_staff``. The value is produced by
    :func:`nou.core.security.passwords.hash_password`, so the plaintext never
    touches the database.
    """
    settings = get_settings()
    if settings.environment is not Environment.LOCAL:
        return
    if os.environ.get("NOU_BILLER_SUPERADMIN") != "1":
        return
    admin_email = os.environ.get("NOU_BILLER_SUPERADMIN_EMAIL", "admin@nouhb.ke")
    admin_password = os.environ.get("NOU_BILLER_SUPERADMIN_PASSWORD", "Demo1234!")
    admin_name = os.environ.get("NOU_BILLER_SUPERADMIN_NAME", "Platform Admin")
    admin_role = os.environ.get("NOU_BILLER_SUPERADMIN_ROLE", "nou_superadmin")
    factory = get_session_factory()
    try:
        async with factory() as session:
            async with session.begin():
                row = await session.execute(
                    text(
                        "SELECT 1 FROM public.nou_staff "
                        "WHERE lower(email) = lower(:email)"
                    ),
                    {"email": admin_email},
                )
                if row.first() is not None:
                    logger.info("superadmin already exists: %s", admin_email)
                    return
                password_hash = hash_password(admin_password)
                await session.execute(
                    text(
                        """
                        INSERT INTO public.nou_staff (
                            id, email, name, role, password_hash, mfa_secret_enc,
                            mfa_enrolled, is_active, last_login_at
                        ) VALUES (
                            :id, :email, :name, :role, :password_hash, NULL, false,
                            true, NULL
                        )
                        """
                    ),
                    {
                        "id": uuid.uuid4(),
                        "email": admin_email,
                        "name": admin_name,
                        "role": admin_role,
                        "password_hash": password_hash,
                    },
                )
        logger.info("seeded N.O.U. superadmin %s/%s", admin_email, admin_role)
    except Exception as e:  # pragma: no cover - best effort for local dev
        logger.error("superadmin bootstrap failed: %s", e)
        raise
"""
assert old2 in s, "old2 missing"
s = s.replace(old2, new2)

# --- Fix 3: lifespan calls async functions ---
old3 = """    _assert_production_adapters()
    _ensure_nou_platform_role()
    _init_superadmin()"""
new3 = """    _assert_production_adapters()
    await _ensure_nou_platform_role()
    await _init_superadmin()"""
assert old3 in s, "old3 missing"
s = s.replace(old3, new3)

p.write_text(s)
print("patched ok")
PY
