from fastapi import APIRouter
from app.modules.pdrive.router import router as pdrive_router
from app.modules.pfood.router import router as pfood_router
from app.modules.psend.router import router as psend_router
from app.modules.pmart.router import router as pmart_router
from app.modules.ppay.router import router as ppay_router
from app.modules.pfix.router import router as pfix_router
from app.modules.pstay.router import router as pstay_router
from app.modules.pbook.router import router as pbook_router
from app.modules.pchat.router import router as pchat_router
from app.modules.pevents.router import router as pevents_router
from app.modules.phome.router import router as phome_router
from app.modules.pwork.router import router as pwork_router
from app.modules.plearn.router import router as plearn_router
from app.modules.ptravel.router import router as ptravel_router
from app.modules.phealth.router import router as phealth_router
from app.modules.nenva.router import router as nenva_router
api_router=APIRouter()
api_router.include_router(pdrive_router,prefix="/pdrive",tags=["pdrive"])
api_router.include_router(pfood_router,prefix="/pfood",tags=["pfood"])
api_router.include_router(psend_router,prefix="/psend",tags=["psend"])
api_router.include_router(pmart_router,prefix="/pmart",tags=["pmart"])
api_router.include_router(ppay_router,prefix="/ppay",tags=["ppay"])
api_router.include_router(pfix_router,prefix="/pfix",tags=["pfix"])
api_router.include_router(pstay_router,prefix="/pstay",tags=["pstay"])
api_router.include_router(pbook_router,prefix="/pbook",tags=["pbook"])
api_router.include_router(pchat_router,prefix="/pchat",tags=["pchat"])
api_router.include_router(pevents_router,prefix="/pevents",tags=["pevents"])
api_router.include_router(phome_router,prefix="/phome",tags=["phome"])
api_router.include_router(pwork_router,prefix="/pwork",tags=["pwork"])
api_router.include_router(plearn_router,prefix="/plearn",tags=["plearn"])
api_router.include_router(ptravel_router,prefix="/ptravel",tags=["ptravel"])
api_router.include_router(phealth_router,prefix="/phealth",tags=["phealth"])
api_router.include_router(nenva_router,prefix="/nenva",tags=["nenva"])