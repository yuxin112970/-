"""启动个人规划管理应用"""

from app.web import create_app
from config import Config

if __name__ == "__main__":
    app = create_app()
    print(f"个人规划管理系统启动在 http://localhost:{Config.FLASK_PORT}")
    print("请确保已配置 .env 文件中的 API 密钥")
    app.run(host="0.0.0.0", port=Config.FLASK_PORT, debug=True)
