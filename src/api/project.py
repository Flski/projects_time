from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from authx import TokenPayload
import os
import datetime
from math import ceil
from security.security import security
from logic.project import get_projects, add_project, get_project, delete_project, update_project
from logic.task import get_tasks, get_task
from dao.dbuser import DBUser
from dao.dbtimelog import DBTimelog

router = APIRouter(tags=["project"])
templates = Jinja2Templates(directory=os.path.join(os.path.dirname("main.py"), "templates"))

@router.get("/projects/{page}/{srt}/{flr}", response_class=HTMLResponse)
async def projects_g(request: Request, page: int, srt: int, flr: int, data: TokenPayload=Depends(security.access_token_required)):
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(page) != int: raise HTTPException(status_code=404, detail="Not found")
    if page <= 0: raise HTTPException(status_code=404, detail="Not found")
    if srt not in [1, 2]: raise HTTPException(status_code=404, detail="Not found")
    if flr not in [0, 1, 2, 3]: raise HTTPException(status_code=404, detail="Not found")
    projects = await get_projects(user[1], srt, flr)
    pages = ceil(len(projects)/10)
    if pages == 0: pages = 1
    if page > pages: raise HTTPException(status_code=404, detail="Not found")
    projects1 = []
    if projects:
        for i in range(len(projects)):
            tasks = await get_tasks(user[1], projects[i][0][0])
            if tasks:
                projects1.append([projects[i], True])
            else:
                projects1.append([projects[i], False])
        projects1 = projects1[(page-1)*10:page*10]
    return templates.TemplateResponse(name="projects.html", request=request, context={"login": user[1],
    "projects": projects1, "page": page, "pages": pages, "srt": srt, "flr": flr})

@router.get("/add_project/{error}", response_class=HTMLResponse)
async def add_project_g(request: Request, error: int, data: TokenPayload=Depends(security.access_token_required)):
    user = await DBUser.get_user_by_login(data.sub)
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
            error_all = ("Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС, "
                         "дата и время создания должны быть не больше текущих даты и времени")
        if error == 5:
            error_all = "Проект создан"
    return templates.TemplateResponse(name="add_project.html", request=request, context={"login": user[1], "csrf_token": csrf_token,
    "error": error, "error_all": error_all})

@router.post("/add_project/{error}", response_class=HTMLResponse)
async def add_project_p(request: Request, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 5): raise HTTPException(status_code=404, detail="Not found")
    form = await request.form()
    name = form.get("name")
    description = form.get("description")
    created_at = form.get("created_at")
    add_project_f = await add_project(user[1], name, created_at, description)
    if add_project_f == True:
        return RedirectResponse(url="/add_project/5", status_code=303)
    else:
        error_g = add_project_f.get("code")
        if error_g:
            return RedirectResponse(url=f"/add_project/{error_g}", status_code=303)
        else:
            return RedirectResponse(url=f"/add_project/0", status_code=303)

@router.get("/project/{project_id}", response_class=HTMLResponse)
async def project_g(request: Request, project_id: int, data: TokenPayload=Depends(security.access_token_required)):
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    project_f = await get_project(user[1], project_id)
    if type(project_f) != dict:
        csrf_token = request.cookies.get("csrf_access_token")
        tasks_f = await get_tasks(user[1], project_f[0])
        tz = datetime.timezone(datetime.timedelta(hours=3), name="MSC")
        sum_time_logs = datetime.timedelta(seconds=0)
        if tasks_f != None and type(tasks_f) != dict and tasks_f != []:
            tasks = True
            for i in tasks_f:
                task_f = await get_task(user[1], project_f[0], i[0])
                time_logs = await DBTimelog.get_time_logs_by_task_id(task_f[0])
                if time_logs:
                    for i in time_logs:
                        if i[2] != None:
                            sum_time_logs += (
                            datetime.datetime.fromisoformat(i[2]) - datetime.datetime.fromisoformat(i[1]))
                        else:
                            sum_time_logs += (datetime.datetime.fromisoformat(
                            str(datetime.datetime.now(tz))[:19]) - datetime.datetime.fromisoformat(i[1]))
        else: tasks = False
        if "days" in str(sum_time_logs):
            sum_time_logs = str(sum_time_logs).replace(" days", "")
            sum_time_logs = "Дни: " + str(sum_time_logs)
        if "day" in str(sum_time_logs):
            sum_time_logs = str(sum_time_logs).replace(" day", "")
            sum_time_logs = "Дни: " + str(sum_time_logs)
        return templates.TemplateResponse(name="project.html", request=request, context={"login": user[1], "name": project_f[1],
        "description": project_f[2] if project_f[2] != None else "", "created_at": project_f[3],
        "csrf_token": csrf_token, "project_id": project_f[0], "tasks": tasks, "duration": sum_time_logs})
    else: raise HTTPException(status_code=404, detail="Not found")

@router.post("/delete_project/{project_id}", response_class=HTMLResponse)
async def project_p(request: Request, project_id: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    form = await request.form()
    if form.get("delete"):
        project_f = await get_project(user[1], project_id)
        if type(project_f) != dict:
            await delete_project(user[1], project_f[0])
            return RedirectResponse(url="/projects/1/1/0", status_code=303)
        else: raise HTTPException(status_code=404, detail="Not found")
    else: raise HTTPException(status_code=404, detail="Not found")

@router.get("/update_project/{project_id}/{error}", response_class=HTMLResponse)
async def update_project_g(request: Request, project_id: int, error: int, data: TokenPayload=Depends(security.access_token_required)):
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 6): raise HTTPException(status_code=404, detail="Not found")
    project_f = await get_project(user[1], project_id)
    if type(project_f) != dict:
        error_all = None
        if error > 0:
            if error == 1:
                error_all = "Проект с данным названием уже существует"
            if error == 2:
                error_all = "Описание не должно превышать 10000 символов"
            if error == 3:
                error_all = ("Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС, "
                         "дата и время создания должны быть не больше текущих даты и времени, "
                         "дата и время создания должна быть не больше даты и времени создания каждой задачи проекта")
            if error == 4:
                error_all = "Длина названия должна быть от 1 до 100 символов"
            if error == 5:
                error_all = "Необходимо изменить минимум 1 поле"
            if error == 6:
                error_all = "Проект изменён"
        csrf_token = request.cookies.get("csrf_access_token")
        return templates.TemplateResponse(name="update_project.html", request=request, context={"login": user[1], "name": project_f[1],
        "description": project_f[2] if project_f[2] != None else "", "created_at": project_f[3], "csrf_token": csrf_token,
        "error": error, "error_all": error_all, "project_id": project_f[0]})
    else: raise HTTPException(status_code=404, detail="Not found")

@router.post("/update_project/{project_id}/{error}", response_class=HTMLResponse)
async def update_project_p(request: Request, project_id: int, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 6): raise HTTPException(status_code=404, detail="Not found")
    project_f = await get_project(user[1], project_id)
    form = await request.form()
    name = form.get("name")
    created_at = form.get("created_at")
    description = form.get("description")
    if type(project_f) != dict:
        update_project_f = await update_project(user[1], project_f[0], name, created_at, description)
        if update_project_f == True:
            return RedirectResponse(url=f"/update_project/{project_f[0]}/6", status_code=303)
        else:
            error_g = update_project_f.get("code")
            if error_g:
                return RedirectResponse(url=f"/update_project/{project_f[0]}/{error_g}", status_code=303)
            else:
                return RedirectResponse(url=f"/update_project/{project_f[0]}/0", status_code=303)
    else: raise HTTPException(status_code=404, detail="Not found")

