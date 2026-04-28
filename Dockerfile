# 使用 micromamba 镜像（带国内源配置方便安装包）
FROM ghcr.io/mamba-org/micromamba:1.5.8-focal

# Switch to root for apt operations
USER root

# Set timezone (fix UTC+8 issue)
RUN apt-get update && apt-get install -y tzdata && \
    ln -sf /usr/share/zoneinfo/Asia/Shanghai /etc/localtime && \
    echo "Asia/Shanghai" > /etc/timezone

SHELL ["/bin/bash", "-lc"]

# Switch back to default micromamba user
USER mambauser

# 配置 conda/mamba 国内镜像
RUN mkdir -p /opt/conda \
  && cat > /opt/conda/.condarc <<'EOF'
channels:
  - https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/bioconda
  - https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge
  - defaults
default_channels:
  - https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main
  - https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/r
ssl_verify: true
EOF
ENV CONDARC=/opt/conda/.condarc

# 安装 Python 及 Flask 依赖
RUN micromamba install -y -n base -c conda-forge -c bioconda \
    python=3.10 \
    pip \
    && micromamba clean -a -y

# 设置工作目录
WORKDIR /app

# 复制 Flask + 静态文件
COPY . /app

# 安装 Flask 项目依赖
RUN micromamba run -n base pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple


# 添加 PATH
ENV PATH="/opt/conda/bin:${PATH}"

# 暴露端口
EXPOSE 5000

# 启动 Flask
CMD ["python", "app.py"]

