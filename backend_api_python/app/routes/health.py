"""
健康检查路由
"""
import os
from flask import Blueprint, jsonify
from datetime import datetime

health_bp = Blueprint('health', __name__)

# 与 frontend/dist/version.json 的 uiBuild 保持一致，便于对照是否已重新部署
_QD_UI_BUILD = os.environ.get("QD_UI_VERSION", "2026-04-21-6").strip() or "2026-04-21-6"


@health_bp.route('/', methods=['GET'])
def index():
    """API 首页"""
    return jsonify({
        'name': 'QuantDinger Python API',
        'version': '2.0.0',
        'status': 'running',
        'timestamp': datetime.now().isoformat(),
        'qd_ui': _QD_UI_BUILD,
    })


@health_bp.route('/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'qd_ui': _QD_UI_BUILD,
    })


@health_bp.route('/api/health', methods=['GET'])
def api_health_check():
    """兼容路径：用于容器健康检查/反代探针等场景。"""
    return health_check()
