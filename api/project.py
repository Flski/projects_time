from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from authx import TokenPayload
import os
from math import ceil
from security.security import security
from logic.project import get_projects, add_project, get_project, delete_project, update_project
from logic.task import get_tasks
from dao.dbuser import DBUser

router = APIRouter(tags=["project"])

templates = Jinja2Templates(directory=os.path.join(os.path.dirname("main.py"), "templates"))

@router.get("/projects/{login}/{page}/{srt}", response_class=HTMLResponse)
async def projects_g(request: Request, login: str, page: int, srt: int, data: TokenPayload=Depends(security.access_token_required)):
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(page) != int: raise HTTPException(status_code=404, detail="Not found")
    if page <= 0: raise HTTPException(status_code=404, detail="Not found")
    if srt not in [1, 2]: raise HTTPException(status_code=404, detail="Not found")
    projects = await get_projects(user[1], srt)
    pages = ceil(len(projects)/10)
    if pages == 0: pages = 1
    if page > pages: raise HTTPException(status_code=404, detail="Not found")
    projects1 = []
    if projects:
        for i in range(len(projects)):
            tasks = await get_tasks(user[1], projects[i][0][1])
            if tasks:
                projects1.append([projects[i], True])
            else:
                projects1.append([projects[i], False])
        projects1 = projects1[(page-1)*10:page*10]
    return templates.TemplateResponse(name="projects.html", request=request, context={"login": user[1],
    "projects": projects1, "page": page, "pages": pages, "srt": srt})

@router.get("/add_project/{login}/{error}", response_class=HTMLResponse)
async def add_project_g(request: Request, login: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(login)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 5): raise HTTPException(status_code=404, detail="Not found")
    csrf_token = request.cookies.get("csrf_access_token")
    error_all = None
    if error > 0:
        if error == 1:
            error_all = "Название должно быть от 1 до 100 символов"
        if error == 2:
            error_all = "Проект с данным названием уже существует"
        if error == 3:
            error_all = "Описание не должно превышать 10000 символов"
        if error == 4:
            error_all = "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ"
        if error == 5:
            error_all = "Проект создан"
    return templates.TemplateResponse(name="add_project.html", request=request, context={"login": user[1], "csrf_token": csrf_token,
    "error": error, "error_all": error_all})

@router.post("/add_project/{login}/{error}", response_class=HTMLResponse)
async def add_project_p(request: Request, login: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(login)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 5): raise HTTPException(status_code=404, detail="Not found")
    form = await request.form()
    name = form.get("name")
    description = form.get("description")
    created_at = form.get("created_at")
    add_project_f = await add_project(user[1], name, created_at, description)
    if add_project_f == True:
        return RedirectResponse(url=f"/add_project/{user[1]}/5", status_code=303)
    else:
        error_g = add_project_f.get("code")
        if error_g:
            return RedirectResponse(url=f"/add_project/{user[1]}/{error_g}", status_code=303)
        else:
            return RedirectResponse(url=f"/add_project/{user[1]}/0", status_code=303)

@router.get("/project/{login}/{project_name}", response_class=HTMLResponse)
async def project_g(request: Request, login: str, project_name: str, data: TokenPayload=Depends(security.access_token_required)):
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(login)
    if not user: raise HTTPException(status_code=403, detail="No access")
    project_f = await get_project(user[1], project_name)
    if type(project_f) != dict:
        csrf_token = request.cookies.get("csrf_access_token")
        return templates.TemplateResponse(name="project.html", request=request, context={"login": user[1], "name": project_f[1],
        "description": project_f[2] if project_f[2] != None else "", "created_at": project_f[3], "project_name": project_f[1], "csrf_token": csrf_token})
    else: raise HTTPException(status_code=404, detail="Not found")

@router.post("/delete_project/{login}/{project_name}", response_class=HTMLResponse)
async def project_p(request: Request, login: str, project_name: str, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(login)
    if not user: raise HTTPException(status_code=403, detail="No access")
    form = await request.form()
    if form.get("delete"):
        project_f = await get_project(user[1], project_name)
        if type(project_f) != dict:
            await delete_project(user[1], project_f[1])
            return RedirectResponse(url=f"/projects/{user[1]}/1/1", status_code=303)
        else: raise HTTPException(status_code=404, detail="Not found")
    else: raise HTTPException(status_code=404, detail="Not found")

@router.get("/update_project/{login}/{project_name}/{error}", response_class=HTMLResponse)
async def update_project_g(request: Request, login: str, project_name: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(login)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 5): raise HTTPException(status_code=404, detail="Not found")
    project_f = await get_project(user[1], project_name)
    if type(project_f) != dict:
        error_all = None
        if error > 0:
            if error == 1:
                error_all = "Проект с данным названием уже существует"
            if error == 2:
                error_all = "Описание не должно превышать 10000 символов"
            if error == 3:
                error_all = "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ"
            if error == 4:
                error_all = "Длина названия должна быть от 1 до 100 символов"
            if error == 5:
                error_all = "Проект изменён"
        csrf_token = request.cookies.get("csrf_access_token")
        return templates.TemplateResponse(name="update_project.html", request=request, context={"login": user[1], "name": project_f[1],
        "description": project_f[2] if project_f[2] != None else "", "created_at": project_f[3], "project_name": project_f[1], "csrf_token": csrf_token,
        "error": error, "error_all": error_all})
    else: raise HTTPException(status_code=404, detail="Not found")

@router.post("/update_project/{login}/{project_name}/{error}", response_class=HTMLResponse)
async def update_project_p(request: Request, login: str, project_name: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(login)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 5): raise HTTPException(status_code=404, detail="Not found")
    project_f = await get_project(user[1], project_name)
    form = await request.form()
    name = form.get("name")
    created_at = form.get("created_at")
    description = form.get("description")
    if type(project_f) != dict:
        update_project_f = await update_project(user[1], project_f[1], name, created_at, description)
        if update_project_f == True:
            return RedirectResponse(url=f"/update_project/{user[1]}/{name.strip()}/5", status_code=303)
        else:
            error_g = update_project_f.get("code")
            if error_g:
                return RedirectResponse(url=f"/update_project/{user[1]}/{project_f[1]}/{error_g}", status_code=303)
            else:
                return RedirectResponse(url=f"/update_project/{user[1]}/{project_f[1]}/0", status_code=303)
    else: raise HTTPException(status_code=404, detail="Not found")

