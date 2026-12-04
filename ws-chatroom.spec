from pathlib import Path


root = Path(SPECPATH)
analysis = Analysis(
    [str(root / "app" / "launcher.py")],
    pathex=[str(root)],
    datas=[(str(root / "app" / "static"), "app/static")],
    hiddenimports=[
        "uvicorn.lifespan.on",
        "uvicorn.loops.asyncio",
        "uvicorn.protocols.http.h11_impl",
        "uvicorn.protocols.websockets.auto",
    ],
)
archive = PYZ(analysis.pure)
executable = EXE(
    archive,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    name="ws-chatroom",
    console=False,
    upx=False,
)
