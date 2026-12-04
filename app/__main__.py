import argparse

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app", description="启动公共聊天室")
    parser.add_argument("--host", default="127.0.0.1", help="监听地址，默认为 127.0.0.1")
    parser.add_argument("--port", type=int, default=8000, help="监听端口，默认为 8000")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port 必须介于 0 至 65535")

    uvicorn.run("app.main:app", host=args.host, port=args.port, workers=1)


if __name__ == "__main__":
    main()
