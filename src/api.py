"""小红书工作流 - FastAPI 接口"""

from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import os

from .workflow import Workflow


app = FastAPI(title="小红书工作流 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

workflow: Optional[Workflow] = None


@app.on_event("startup")
async def startup_event():
    """启动时自动初始化 workflow"""
    global workflow
    api_key = os.environ.get("MINIMAX_API_KEY")
    root = Path(os.environ.get("XHS_ROOT", "~/xiaohongshu")).expanduser()
    root.mkdir(parents=True, exist_ok=True)
    if api_key:
        workflow = Workflow(root=root, api_key=api_key)


def init_workflow(root: Path, api_key: str):
    """手动初始化工作流"""
    global workflow
    workflow = Workflow(root=root, api_key=api_key)


class GenerateRequest(BaseModel):
    """生成请求"""
    topic: str
    style: Optional[str] = "default"
    with_image: Optional[bool] = True
    user_context: Optional[str] = None


class LearnRequest(BaseModel):
    """学习请求"""
    post_text: str
    style_name: str


class LearnMultipleRequest(BaseModel):
    """多帖学习请求"""
    posts: list[str]
    style_name: str


class SearchRequest(BaseModel):
    """搜索请求"""
    keyword: Optional[str] = None
    tags: Optional[list[str]] = None


@app.get("/")
async def root():
    """根路径"""
    return {"message": "小红书工作流 API", "version": "1.0.0"}


@app.get("/health")
async def health():
    """健康检查"""
    return {"status": "ok"}


@app.post("/generate")
async def generate(req: GenerateRequest):
    """全自动生成文案+图片"""
    if not workflow:
        raise HTTPException(status_code=500, detail="Workflow not initialized")

    try:
        result = await workflow.generate_async(
            topic=req.topic,
            style=req.style or "default",
            with_image=req.with_image if req.with_image is not None else True,
            user_context=req.user_context,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/learn")
async def learn(req: LearnRequest):
    """学习爆款帖子（风格+内容）"""
    if not workflow:
        raise HTTPException(status_code=500, detail="Workflow not initialized")

    try:
        result = workflow.learn_post(req.post_text, req.style_name)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/learn/multiple")
async def learn_multiple(req: LearnMultipleRequest):
    """从多个帖子学习"""
    if not workflow:
        raise HTTPException(status_code=500, detail="Workflow not initialized")

    try:
        result = workflow.learn_posts(req.posts, req.style_name)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/styles")
async def list_styles():
    """列出所有学习的风格"""
    if not workflow:
        raise HTTPException(status_code=500, detail="Workflow not initialized")

    try:
        styles = workflow.list_styles()
        return {"styles": styles, "count": len(styles)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/styles/{style_name}")
async def get_style(style_name: str):
    """获取指定风格的详细信息"""
    if not workflow:
        raise HTTPException(status_code=500, detail="Workflow not initialized")

    style = workflow.style_learner.load_style(style_name)
    if not style:
        raise HTTPException(status_code=404, detail=f"Style '{style_name}' not found")

    return style


@app.get("/manifest")
async def get_manifest():
    """获取内容索引"""
    if not workflow:
        raise HTTPException(status_code=500, detail="Workflow not initialized")

    try:
        manifest = workflow.get_manifest()
        return manifest
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/content/{content_id}")
async def get_content(content_id: str):
    """获取内容详情"""
    if not workflow:
        raise HTTPException(status_code=500, detail="Workflow not initialized")

    content = workflow.get_content(content_id)
    if not content:
        raise HTTPException(status_code=404, detail=f"Content '{content_id}' not found")

    return content


@app.post("/search")
async def search(req: SearchRequest):
    """搜索内容"""
    if not workflow:
        raise HTTPException(status_code=500, detail="Workflow not initialized")

    try:
        results = workflow.search(
            keyword=req.keyword,
            tags=req.tags,
        )
        return {"results": results, "count": len(results)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def run_server(root: Path, api_key: str, host: str = "0.0.0.0", port: int = 8000):
    """运行服务器"""
    init_workflow(root, api_key)
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="小红书工作流 API")
    parser.add_argument("--root", type=str, default="~/xiaohongshu", help="数据存储目录")
    parser.add_argument("--api-key", type=str, required=True, help="MiniMax API Key")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="监听地址")
    parser.add_argument("--port", type=int, default=8000, help="监听端口")

    args = parser.parse_args()

    root_path = Path(args.root).expanduser()
    root_path.mkdir(parents=True, exist_ok=True)

    run_server(root_path, args.api_key, args.host, args.port)