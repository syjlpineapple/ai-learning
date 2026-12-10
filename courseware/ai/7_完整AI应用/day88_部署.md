---
kind: lesson
outline: [2, 2]
uses: ["Docker","端口映射","健康检查"]
---

# Day 88：部署

把 HTTP 应用放进一个能在其他机器复现的镜像。

## 一、概念

镜像包含代码和依赖，容器运行时提供配置、持久数据和端口。先建一个空部署目录，拷入 Day 79 的 `service.py`。在该目录用如下命令生成 Python 3.13 的依赖和锁文件。

```powershell
uv init --bare --no-workspace --python 3.13
uv add --no-sync fastapi uvicorn
uv export --frozen --format requirements-txt --no-dev --no-emit-project --output-file requirements.lock
```

## 二、演示

```dockerfile
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.lock .
RUN python -m pip install --no-cache-dir --require-hashes -r requirements.lock
COPY service.py .
USER 65534:65534
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "service:app", "--host", "0.0.0.0", "--port", "8000"]
```

用 `docker build -t assistant-demo .` 构建，然后用 `docker run --rm -p 127.0.0.1:8000:8000 assistant-demo` 启动。另一终端执行 `Invoke-RestMethod http://127.0.0.1:8000/health`，验收值为 `status=ok`。部署完整项目时还需安装实际业务依赖，给 SQLite 配置有写权限的运行时数据目录和挂载卷。

## 三、今天的作业

准备上述目录和锁文件，记录构建和健康检查实际输出。给构建目录写 .dockerignore 排除本地配置，并检查镜像历史中无凭据。增设一条持久化验收，重建容器后继续读取测试会话。

## 四、小测

**为何应用在容器内监听 0.0.0.0，而宿主映射使用 127.0.0.1？**

<details>
<summary>答案</summary>

容器内监听允许转发流量到达服务，宿主绑定限制本机访问。

</details>

[Dockerfile 指令参考](https://docs.docker.com/reference/dockerfile/)

<!-- 讲评：交作业后追加 -->
