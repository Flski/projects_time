from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from authx import TokenPayload
from math import ceil
from security.security import security
from dao.dbuser import DBUser
from logic.project import get_project
from logic.task import get_tasks, add_task, get_task, delete_task, update_task
from logic.timer import start, pause, stop
from dao.dbtimelog import DBTimelog
import os
import datetime

router = APIRouter(tags=["task"])

templates = Jinja2Templates(directory=os.path.join(os.path.dirname("main.py"), "templates"))

@router.get("/tasks/{project_id}/{page}/{srt}/{flr}", response_class=HTMLResponse)
async def tasks_g(request: Request, project_id: int, page: int, srt: int, flr: int, data: TokenPayload=Depends(security.access_token_required)):
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if srt not in [1, 2]: raise HTTPException(status_code=404, detail="Not found")
    if flr not in [0, 1, 2, 3, 4]: raise HTTPException(status_code=404, detail="Not found")
    project_f = await get_project(user[1], project_id)
    if type(project_f) != dict:
        tasks = await get_tasks(user[1], project_f[0], srt)
        if tasks:
            if flr == 1:
                tasks = [i for i in tasks if i[3] == "start"]
            if flr == 2:
                tasks = [i for i in tasks if i[3] == "pause"]
            if flr == 3:
                tasks = [i for i in tasks if i[3] == "passive"]
            if flr == 4:
                tasks = [i for i in tasks if i[3] == "stop"]
        pages = ceil(len(tasks)/10)
        if pages == 0: pages = 1
        if 0 < page > pages: raise HTTPException(status_code=404, detail="Not found")
        return templates.TemplateResponse(name="tasks.html", request=request, context={"login": user[1],
        "project_id": project_f[0], "project_name": project_f[1], "tasks": tasks[(page-1)*10:page*10], "pages": pages, "page": page, "srt": srt, "flr": flr})
    else: raise HTTPException(status_code=404, detail="Not found")

@router.get("/add_task/{project_id}/{error}", response_class=HTMLResponse)
async def add_task_g(request: Request, project_id: int, error: int, data: TokenPayload=Depends(security.access_token_required)):
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 6): raise HTTPException(status_code=404, detail="Not found")
    project_f = await get_project(user[1], project_id)
    if type(project_f) != dict:
        csrf_token = request.cookies.get("csrf_access_token")
        error_all = None
        if error > 0:
            if error == 1:
                error_all = "Задача с данным названием уже есть для проекта"
            if error == 2:
                error_all = ("Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС, "
                             "дата и время создания должны быть не больше текущих даты и времени, "
                             "дата и время старта должны быть не меньше даты и времени создания, "
                             "дата и время старта должна быть меньше даты и времени завершения, "
                             "дата и время завершения не могут быть введены без даты и времени старта")
            if error == 3:
                error_all = "Дата и время завершения не может быть введена без даты и времени начала"
            if error == 4:
                error_all = "Описание не должно превышать 10000 символов"
            if error == 5:
                error_all = "Длина названия должна быть от 1 до 100 символов"
            if error == 6:
                error_all = "Задача создана"
        return templates.TemplateResponse(name="add_task.html", request=request, context={"login": user[1],
        "project_id": project_f[0], "csrf_token": csrf_token, "error": error, "error_all": error_all})
    else: raise HTTPException(status_code=404, detail="Not found")

@router.post("/add_task/{project_id}/{error}", response_class=HTMLResponse)
async def add_task_p(request: Request, project_id: int, error: int, data: TokenPayload=Depends(security.access_token_required)):
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 6): raise HTTPException(status_code=404, detail="Not found")
    project_f = await get_project(user[1], project_id)
    if type(project_f) != dict:
        form = await request.form()
        name = form.get("name")
        created_at = form.get("created_at")
        description = form.get("description")
        datetime_start = form.get("datetime_start")
        datetime_end = form.get("datetime_end")
        add_task_f = await add_task(user[1], project_id, name, created_at, description, datetime_start, datetime_end)
        if add_task_f == True:
            return RedirectResponse(url=f"/add_task/{project_f[0]}/6", status_code=303)
        else:
            error_g = add_task_f.get("code")
            if error_g:
                return RedirectResponse(url=f"/add_task/{project_f[0]}/{error_g}", status_code=303)
            else:
                return RedirectResponse(url=f"/add_task/{project_f[0]}/0", status_code=303)
    else: raise HTTPException(status_code=404, detail="Not found")

@router.get("/task/{project_id}/{task_id}", response_class=HTMLResponse)
async def task_g(request: Request, project_id: int, task_id: int, data: TokenPayload=Depends(security.access_token_required)):
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    project_f = await get_project(user[1], project_id)
    if type(project_f) != dict:
        task_f = await get_task(user[1], project_f[0], task_id)
        if type(task_f) != dict and task_f != None:
            csrf_token = request.cookies.get("csrf_access_token")
            time_logs = await DBTimelog.get_time_logs_by_task_id(task_f[0])

            sum_time_logs = None
            datetime_start = None
            datetime_end = None
            tz = datetime.timezone(datetime.timedelta(hours=3), name="MSC")

            if time_logs:
                datetime_start = time_logs[0][1]
                if task_f[3] == "stop":
                    datetime_end = time_logs[-1][2]
                sum_time_logs = datetime.timedelta(seconds=0)
                for i in time_logs:
                    if i[2] != None:
                        sum_time_logs += (datetime.datetime.fromisoformat(i[2])-datetime.datetime.fromisoformat(i[1]))
                    else:
                        sum_time_logs += (datetime.datetime.fromisoformat(str(datetime.datetime.now(tz))[:19]) - datetime.datetime.fromisoformat(i[1]))

            if task_f[3] == "passive":
                status = "Пассивный"
            if task_f[3] == "start":
                status = "Старт"
            if task_f[3] == "stop":
                status = "Завершённая"
            if task_f[3] == "pause":
                status = "Пауза"

            if "days" in str(sum_time_logs):
                sum_time_logs = str(sum_time_logs).replace(" days", "")
                sum_time_logs = "Дни: " + str(sum_time_logs)
            if "day" in str(sum_time_logs):
                sum_time_logs = str(sum_time_logs).replace(" day", "")
                sum_time_logs = "Дни: " + str(sum_time_logs)

            return templates.TemplateResponse(name="task.html", request=request, context={"login": user[1],
            "project_id": project_f[0], "project_name": project_f[1], "project_created_at": project_f[3], "task_id": task_f[0], "name": task_f[1],
            "description": task_f[2] if task_f[2] != None else "", "status": status,
            "created_at": task_f[4], "duration": sum_time_logs,
            "datetime_start": datetime_start, "datetime_end": datetime_end, "csrf_token": csrf_token})
        else: raise HTTPException(status_code=404, detail="Not found")
    else: raise HTTPException(status_code=404, detail="Not found")

@router.post("/delete_task/{project_id}/{task_id}")
async def task_p(request: Request, project_id: int, task_id: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    form = await request.form()
    if form.get("delete"):
        project_f = await get_project(user[1], project_id)
        if type(project_f) != dict:
            task_f = await get_task(user[1], project_f[0], task_id)
            if type(task_f) != dict and task_f != None:
                await delete_task(user[1], project_f[0], task_f[0])
                return RedirectResponse(url=f"/tasks/{project_f[0]}/1/1/0", status_code=303)
            else: raise HTTPException(status_code=404, detail="Not found")
        else: raise HTTPException(status_code=404, detail="Not found")
    else: raise HTTPException(status_code=404, detail="Not found")

@router.get("/update_task/{project_id}/{task_id}/{error}", response_class=HTMLResponse)
async def update_task_g(request: Request, project_id: int, task_id: int, error: int, data: TokenPayload=Depends(security.access_token_required)):
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 7): raise HTTPException(status_code=404, detail="Not found")
    project_f = await get_project(user[1], project_id)
    if type(project_f) != dict:
        task_f = await get_task(user[1], project_f[0], task_id)
        if type(task_f) != dict and task_f != None:
            csrf_token = request.cookies.get("csrf_access_token")

            time_logs = await DBTimelog.get_time_logs_by_task_id(task_f[0])

            datetime_start = None
            datetime_end = None
            if time_logs:
                datetime_start = time_logs[0][1]
                if task_f[3] == "stop":
                    datetime_end = time_logs[-1][2]

            error_all = None
            if error > 0:
                if error == 1:
                    error_all = "Задача с данным названием уже есть для проекта"
                if error == 2:
                    error_all = ("Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС, "
                             "дата и время создания должны быть не больше текущих даты и времени, "
                             "дата и время старта должны быть не меньше даты и времени создания, "
                             "дата и время старта должна быть меньше даты и времени завершения, "
                             "дата и время завершения не могут быть введены без даты и времени старта")
                if error == 3:
                    error_all = "Дата и время завершения не может быть введена без даты и времени начала"
                if error == 4:
                    error_all = "Описание не должно превышать 10000 символов"
                if error == 5:
                    error_all = "Длина названия должна быть от 1 до 100 символов"
                if error == 6:
                    error_all = "Необходимо изменить минимум 1 поле"
                if error == 7:
                    error_all = "Задача изменена"

            return templates.TemplateResponse(name="update_task.html", request=request, context={"login": user[1],
            "project_id": project_f[0], "task_id": task_f[0],
            "name": task_f[1], "description": task_f[2] if task_f[2] != None else "",
            "created_at": task_f[4], "datetime_start": datetime_start if datetime_start != None else "",
            "datetime_end": datetime_end if datetime_end != None else "", "csrf_token": csrf_token, "error": error, "error_all": error_all})
        else: raise HTTPException(status_code=404, detail="Not found")
    else: raise HTTPException(status_code=404, detail="Not found")

@router.post("/update_task/{project_id}/{task_id}/{error}")
async def update_task_p(request: Request, project_id: int, task_id: int, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 7): raise HTTPException(status_code=404, detail="Not found")
    project_f = await get_project(user[1], project_id)
    if type(project_f) != dict:
        task_f = await get_task(user[1], project_f[0], task_id)
        if type(task_f) != dict and task_f != None:
            form = await request.form()
            name = form.get("name")
            created_at = form.get("created_at")
            description = form.get("description")
            datetime_start = form.get("datetime_start")
            datetime_end = form.get("datetime_end")
            update_task_f = await update_task(user[1], project_f[0], task_f[0], name, created_at, description, datetime_start, datetime_end)
            if update_task_f == True:
                return RedirectResponse(url=f"/update_task/{project_f[0]}/{task_f[0]}/7", status_code=303)
            else:
                error_g = update_task_f.get("code")
                if error_g:
                    return RedirectResponse(url=f"/update_task/{project_f[0]}/{task_f[0]}/{error_g}", status_code=303)
                else:
                    return RedirectResponse(url=f"/update_task/{project_f[0]}/{task_f[0]}/0", status_code=303)
        else: raise HTTPException(status_code=404, detail="Not found")
    else:
        raise HTTPException(status_code=404, detail="Not found")

@router.post("/timer/{project_id}/{task_id}")
async def timer_p(request: Request, project_id: int, task_id: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: return HTTPException(status_code=403, detail="No access")
    project_f = await get_project(user[1], project_id)
    if type(project_f) != dict:
        task_f = await get_task(user[1], project_f[0], task_id)
        if type(task_f) != dict and task_f != None:
            form = await request.form()
            start_f = form.get("start")
            pause_f = form.get("pause")
            stop_f = form.get("stop")
            if start_f:
                await start(user[1], project_f[0], task_f[0])
            if pause_f:
                await pause(user[1], project_f[0], task_f[0])
            if stop_f:
                await stop(user[1], project_f[0], task_f[0])
            return RedirectResponse(url=f"/task/{project_f[0]}/{task_f[0]}", status_code=303)
        else: raise HTTPException(status_code=404, detail="Not found")
    else:
        raise HTTPException(status_code=404, detail="Not found")
