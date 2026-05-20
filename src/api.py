"""小红书爆款自动化工作流 API"""

from pathlib import Path
from typing import Optional, List
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import os

from .workflow import WorkflowEngine, Workflow as OldWorkflow
from .models import WorkflowConfig


app = FastAPI(title="小红书爆款自动化工作流 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局工作流引擎
workflow_engine: Optional[WorkflowEngine] = None
# 向后兼容：旧版工作流
workflow: Optional[OldWorkflow] = None


class CreateWorkflowRequest(BaseModel):
    """创建工作流请求"""
    name: str
    config: dict


class RunNodeRequest(BaseModel):
    """运行节点请求"""
    input_data: dict


@app.on_event("startup")
async def startup_event():
    """启动时初始化 workflow"""
    global workflow_engine, workflow
    workflow_engine = WorkflowEngine(Path("data"))

    # 初始化旧版工作流（向后兼容）
    api_key = os.environ.get("MINIMAX_API_KEY")
    root = Path(os.environ.get("XHS_ROOT", "~/xiaohongshu")).expanduser()
    root.mkdir(parents=True, exist_ok=True)
    if api_key:
        workflow = OldWorkflow(root=root, api_key=api_key)


def init_workflow(root: Path, api_key: str):
    """手动初始化工作流"""
    global workflow
    workflow = OldWorkflow(root=root, api_key=api_key)


def init_workflow_engine(root: Path = None):
    """手动初始化工作流引擎"""
    global workflow_engine
    workflow_engine = WorkflowEngine(root or Path("data"))


# ==================== 工作流管理 ====================

@app.post("/workflows", response_model=dict)
async def create_workflow(request: CreateWorkflowRequest) -> dict:
    """创建工作流

    Args:
        request: {
            "name": "工作流名称",
            "config": {
                "scrape": {...},
                "analyze": {...},
                "generate": {...},
                "image": {...},
                "publish": {...}
            }
        }

    Returns:
        {
            "workflow_id": "wf_20260520_123456",
            "status": "pending",
            "nodes": ["scraper", "analyzer", "generator", "image_generator", "publisher"]
        }
    """
    if workflow_engine is None:
        raise HTTPException(status_code=500, detail="Workflow engine not initialized")

    config = WorkflowConfig(
        name=request.name,
        scrape=request.config.get("scrape", {}),
        analyze=request.config.get("analyze", {}),
        generate=request.config.get("generate", {}),
        image=request.config.get("image", {}),
        publish=request.config.get("publish", {})
    )

    state = workflow_engine.create_workflow(config)
    return {
        "workflow_id": state.workflow_id,
        "status": state.status,
        "nodes": list(workflow_engine.node_instances.keys())
    }


@app.get("/workflows", response_model=dict)
async def list_workflows() -> dict:
    """列出工作流"""
    state = workflow_engine.get_workflow_state() if workflow_engine else None
    if state:
        return {
            "workflows": [{
                "workflow_id": state.workflow_id,
                "status": state.status,
                "created_at": state.created_at.isoformat()
            }]
        }
    return {"workflows": []}


@app.get("/workflows/{workflow_id}", response_model=dict)
async def get_workflow(workflow_id: str) -> dict:
    """获取工作流状态"""
    if workflow_engine is None:
        raise HTTPException(status_code=500, detail="Workflow engine not initialized")

    state = workflow_engine.get_workflow_state()
    if not state or state.workflow_id != workflow_id:
        raise HTTPException(status_code=404, detail="Workflow not found")

    return {
        "workflow_id": state.workflow_id,
        "status": state.status,
        "current_node": state.current_node,
        "results": {k: {"success": True} for k in state.results.keys()},
        "error": state.error,
        "created_at": state.created_at.isoformat(),
        "updated_at": state.updated_at.isoformat()
    }


@app.delete("/workflows/{workflow_id}")
async def delete_workflow(workflow_id: str) -> dict:
    """删除工作流"""
    return {"message": "Workflow deleted", "workflow_id": workflow_id}


@app.post("/workflows/{workflow_id}/run", response_model=dict)
async def run_workflow(workflow_id: str, background_tasks: BackgroundTasks) -> dict:
    """运行工作流

    Args:
        workflow_id: 工作流 ID

    Returns:
        {
            "workflow_id": "wf_xxx",
            "status": "running",
            "message": "Workflow started in background"
        }
    """
    if workflow_engine is None:
        raise HTTPException(status_code=500, detail="Workflow engine not initialized")

    state = workflow_engine.get_workflow_state()
    if not state or state.workflow_id != workflow_id:
        raise HTTPException(status_code=404, detail="Workflow not found")

    # 异步运行
    async def run():
        try:
            await workflow_engine.run({"mode": "search", "query": "测试", "limit": 5})
        except Exception as e:
            print(f"Workflow error: {e}")

    background_tasks.add_task(run)

    return {
        "workflow_id": workflow_id,
        "status": "running",
        "message": "Workflow started in background"
    }


@app.post("/workflows/{workflow_id}/stop", response_model=dict)
async def stop_workflow(workflow_id: str) -> dict:
    """停止工作流"""
    return {"message": "Workflow stopped", "workflow_id": workflow_id}


# ==================== 节点操作 ====================

@app.get("/workflows/{workflow_id}/nodes", response_model=dict)
async def list_nodes(workflow_id: str) -> dict:
    """列出节点"""
    if workflow_engine is None:
        raise HTTPException(status_code=500, detail="Workflow engine not initialized")

    return {"nodes": workflow_engine.nodes}


@app.get("/workflows/{workflow_id}/nodes/{node_name}", response_model=dict)
async def get_node_result(workflow_id: str, node_name: str) -> dict:
    """获取节点输出"""
    if workflow_engine is None:
        raise HTTPException(status_code=500, detail="Workflow engine not initialized")

    result = workflow_engine.get_node_result(node_name)
    return {"node": node_name, "result": result}


@app.post("/workflows/{workflow_id}/nodes/{node_name}/rerun", response_model=dict)
async def rerun_node(workflow_id: str, node_name: str, request: RunNodeRequest) -> dict:
    """重新运行节点"""
    if workflow_engine is None:
        raise HTTPException(status_code=500, detail="Workflow engine not initialized")

    try:
        result = await workflow_engine.run_node(node_name, request.input_data)
        return {"node": node_name, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 节点配置 ====================

@app.get("/nodes", response_model=dict)
async def list_available_nodes() -> dict:
    """列出可用节点"""
    if workflow_engine is None:
        raise HTTPException(status_code=500, detail="Workflow engine not initialized")

    return {"nodes": workflow_engine.nodes}


@app.get("/nodes/{name}/config", response_model=dict)
async def get_node_config(name: str) -> dict:
    """获取节点配置模板"""
    from .registry import get_registry
    registry = get_registry()
    config = registry.get_config(name)
    return {"node": name, "config": config}


# ==================== 向后兼容：旧版 API ====================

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
async def health_check() -> dict:
    """健康检查"""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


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


# ==================== 主入口 ====================

def run_server(host: str = "0.0.0.0", port: int = 5555):
    """运行服务器"""
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="小红书工作流 API")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="监听地址")
    parser.add_argument("--port", type=int, default=5555, help="监听端口")

    args = parser.parse_args()

    run_server(args.host, args.port)