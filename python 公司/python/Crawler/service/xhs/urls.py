from . import views
from fastapi import APIRouter

router = APIRouter(prefix='')

router.add_api_route('', views.add_account, methods=[''])
router.add_api_route('_', views.expire_account, methods=[''])
router.add_api_route('n', views.account_list, methods=[''])
router.add_api_route('', views.detail, methods=[''])
router.add_api_route('', views.comments, methods=[''])
router.add_api_route('', views.replys, methods=[''])
router.add_api_route('', views.search, methods=[''])
router.add_api_route('', views.user, methods=[''])