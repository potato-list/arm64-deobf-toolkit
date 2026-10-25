from . import views
from fastapi import APIRouter

router = APIRouter(prefix='')

router.add_api_route('', views.add, methods=[''])
router.add_api_route('', views.list, methods=[''])
router.add_api_route('', views.remove, methods=[''])
router.add_api_route('', views.disable, methods=[''])
router.add_api_route('', views.enable, methods=[''])
