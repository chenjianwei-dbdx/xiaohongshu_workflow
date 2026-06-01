"""小红书爆款自动化工作流 API"""

from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn
import os
import asyncio

from .workflow import WorkflowEngine, Workflow as OldWorkflow
from .models import WorkflowConfig
from .nodes.publisher import PublisherNode
from .config import SAU_PATH, SAU_ACCOUNT, MINIMAX_API_KEY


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

# 事件队列（用于 SSE）
event_queues: Dict[str, asyncio.Queue] = {}

# 节点定义
NODES = ["generator", "image_generator", "publisher"]
NODE_NAMES = {
    "generator": "文案生成",
    "image_generator": "图片生成",
    "publisher": "上传发布"
}


def _get_sau_path() -> Path:
    """获取 social-auto-upload 项目路径。"""
    return Path(SAU_PATH).expanduser()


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
                "generate": {...},
                "image": {...},
                "publish": {...}
            }
        }

    Returns:
        {
            "workflow_id": "wf_20260520_123456",
            "status": "pending",
            "nodes": ["generator", "image_generator", "publisher"]
        }
    """
    if workflow_engine is None:
        raise HTTPException(status_code=500, detail="Workflow engine not initialized")

    config = WorkflowConfig(
        name=request.name,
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
        "results": state.results,  # 返回完整结果供前端预览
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
            await workflow_engine.run({"topic": "测试"})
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


@app.get("/favicon.ico")
async def favicon():
    """返回空 favicon 避免 404"""
    return b""


@app.get("/index.html")
async def serve_frontend():
    """服务前端页面"""
    frontend_path = Path(__file__).parent.parent / "frontend" / "index.html"
    return FileResponse(str(frontend_path))


@app.get("/health")
async def health_check() -> dict:
    """健康检查"""
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


# ==================== 前端可视化 API ====================

@app.get("/api/workflow/status")
async def get_workflow_status() -> dict:
    """获取工作流状态（用于前端进度显示）"""
    global workflow_engine

    if workflow_engine is None:
        return {
            "status": "idle",
            "nodes": [],
            "progress": 0
        }

    state = workflow_engine.get_workflow_state()
    if not state:
        return {
            "status": "idle",
            "nodes": [],
            "progress": 0
        }

    # 计算进度
    completed_nodes = list(state.results.keys())
    progress = (len(completed_nodes) / len(NODES)) * 100

    # 构建每个节点的状态
    node_status = []
    for node in NODES:
        node_info = {
            "id": node,
            "name": NODE_NAMES[node],
            "status": "pending",  # pending, running, completed, failed
            "progress": 0,
            "error": None,
            "data": None
        }

        if node in completed_nodes:
            node_info["status"] = "completed"
            node_info["progress"] = 100
            node_info["data"] = _simplify_result(state.results.get(node, {}))
        elif state.current_node == node:
            node_info["status"] = "running"
            node_info["progress"] = 50  # 假设运行中
        elif state.status == "failed" and state.error:
            node_info["status"] = "failed"
            node_info["error"] = state.error

        node_status.append(node_info)

    return {
        "workflow_id": state.workflow_id,
        "status": state.status,
        "current_node": state.current_node,
        "nodes": node_status,
        "progress": progress,
        "error": state.error,
        "created_at": state.created_at.isoformat(),
        "updated_at": state.updated_at.isoformat()
    }


def _simplify_result(data: Any) -> dict:
    """简化结果数据，用于前端显示"""
    if not data:
        return {}

    if isinstance(data, dict):
        result = {}
        for key, value in data.items():
            if key in ["notes", "patterns", "recommendations"]:
                continue  # 跳过大数据
            if isinstance(value, str) and len(value) > 200:
                result[key] = value[:200] + "..."
            elif not isinstance(value, (dict, list)):
                result[key] = value
            else:
                result[key] = value
        return result
    return {}


@app.post("/api/workflow/start")
async def start_workflow(request: dict) -> dict:
    """启动工作流

    请求体:
    {
        "query": "创作主题",
        "dry_run": true/false  // 是否草稿模式
    }
    """
    global workflow_engine

    if workflow_engine is None:
        workflow_engine = WorkflowEngine(Path("data"))

    # 获取用户输入
    query = request.get("query", "")
    dry_run = request.get("dry_run", True)

    if not query:
        return {"error": "请输入创作主题", "status": "failed"}

    config = WorkflowConfig(
        name="小红书工作流",
        generate={"minimax_api_key": MINIMAX_API_KEY},
        image={"minimax_api_key": MINIMAX_API_KEY},
        publish={"account": SAU_ACCOUNT, "dry_run": dry_run}
    )

    state = workflow_engine.create_workflow(config)

    # 在后台运行，传递创作主题
    asyncio.create_task(_run_workflow_background(workflow_engine, query, dry_run))

    return {
        "workflow_id": state.workflow_id,
        "status": "running",
        "message": f"工作流已启动，正在为「{query}」生成内容",
        "dry_run": dry_run,
        "warning": "草稿模式，不会真正发布到小红书" if dry_run else "注意：即将真正发布到小红书！"
    }


async def _run_workflow_background(engine: WorkflowEngine, query: str, dry_run: bool):
    """后台运行工作流"""
    try:
        await engine.run({
            "topic": query,
        })
    except Exception as e:
        print(f"Workflow error: {e}")


@app.get("/api/workflow/qrcode")
async def get_qrcode() -> dict:
    """获取登录二维码"""
    sau_path = _get_sau_path()
    if not sau_path.exists():
        raise HTTPException(status_code=500, detail=f"social-auto-upload 路径不存在: {sau_path}")

    # 检查是否已有有效 cookie
    cookie_file = sau_path / "cookies" / "xiaohongshu_default.json"
    if cookie_file.exists():
        return {
            "needs_qrcode": False,
            "message": "已登录"
        }

    # 需要生成二维码
    return {
        "needs_qrcode": True,
        "message": "请扫描二维码登录",
        "qrcode_path": "/api/workflow/qrcode/image"
    }


@app.get("/api/workflow/qrcode/image")
async def get_qrcode_image():
    """获取二维码图片"""
    sau_path = _get_sau_path()
    qr_files = sorted(sau_path.glob("cookies/*xhs_login_qrcode*.png"))

    if not qr_files:
        raise HTTPException(status_code=404, detail="二维码尚未生成，请先启动登录")

    latest = qr_files[-1]
    return FileResponse(str(latest), media_type="image/png")


@app.post("/api/workflow/login")
async def trigger_login() -> dict:
    """触发登录流程"""
    sau_path = _get_sau_path()
    if not sau_path.exists():
        raise HTTPException(status_code=500, detail=f"social-auto-upload 路径不存在: {sau_path}")

    # 在后台启动登录
    asyncio.create_task(_run_login_background())

    return {
        "message": "正在打开浏览器登录",
        "qrcode_path": "/api/workflow/qrcode/image"
    }


async def _run_login_background():
    """后台运行登录"""
    sau_path = _get_sau_path()

    proc = await asyncio.create_subprocess_exec(
        "uv", "run", "python", "sau_cli.py", "xiaohongshu", "login", "--account", "default",
        cwd=str(sau_path),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    await proc.communicate()


@app.get("/api/login/status")
async def get_login_status() -> dict:
    """获取登录状态"""
    sau_path = _get_sau_path()
    cookie_file = sau_path / "cookies" / "xiaohongshu_default.json"

    return {
        "logged_in": cookie_file.exists(),
        "cookie_path": str(cookie_file) if cookie_file.exists() else None
    }


@app.post("/api/workflow/publish")
async def publish_workflow(request: dict) -> dict:
    """发布工作流结果到小红书（需要用户确认）"""
    global workflow_engine

    workflow_id = request.get("workflow_id")

    if workflow_engine is None:
        return {"error": "工作流引擎未初始化"}

    state = workflow_engine.get_workflow_state()
    if not state or state.workflow_id != workflow_id:
        return {"error": "工作流不存在"}

    # 重新创建 publisher 节点（dry_run=False）
    publisher = PublisherNode(
        sau_path=SAU_PATH,
        account=SAU_ACCOUNT,
        dry_run=False
    )

    # 获取生成结果
    gen_data = state.results.get("generator", {})
    img_data = state.results.get("image_generator", {})
    if not gen_data or not img_data:
        return {"status": "failed", "error": "工作流结果不完整，无法发布"}

    input_data = {
        "title": gen_data.get("title", ""),
        "content": gen_data.get("content", ""),
        "tags": gen_data.get("tags", []),
        "cover": img_data.get("cover", ""),
        "content_images": img_data.get("content_images", [])
    }

    # 执行发布
    result = await publisher.execute(input_data)

    if result.success:
        return {
            "status": "published",
            "note_id": result.data.get("note_id"),
            "url": result.data.get("url"),
            "published_at": result.data.get("published_at")
        }
    else:
        return {
            "status": "failed",
            "error": result.error
        }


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
