from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
import nominal

router = APIRouter(prefix="/api", tags=["datasets"])

@router.get("/datasets", response_class=JSONResponse)
def get_all_datasets():
    try:
        client = nominal.NominalClient.from_profile("stratolaunch")
        datasets = client.search_datasets()
        print(datasets)  # Debugging line to check fetched datasets
        # Handle None, single object, or list
        if datasets is None:
            datasets = []
        elif not isinstance(datasets, list):
            datasets = [datasets]
        # Return only name and rid for each dataset
        datasets_list = []
        for ds in datasets:
            name = getattr(ds, 'name', None)
            rid = getattr(ds, 'rid', None)
            datasets_list.append({'name': name, 'rid': rid})
        return datasets_list
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
