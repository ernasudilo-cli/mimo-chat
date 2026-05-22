from setuptools import setup, find_packages

setup(
    name="mimo-chat",
    version="1.0.0",
    description="Full-stack chat platform powered by Xiaomi MiMo v2.5 Pro",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "fastapi>=0.110",
        "uvicorn[standard]>=0.27",
        "sqlalchemy>=2.0",
        "httpx>=0.27",
        "python-dotenv>=1.0",
        "pydantic>=2.0",
    ],
    entry_points={
        "console_scripts": [
            "mimo-chat=backend.app:main",
        ],
    },
)
