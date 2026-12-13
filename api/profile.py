from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from authx import TokenPayload
import os
from security.security import security
from logic.user import update_login, update_password, delete_user
from logic.project import get_projects
from logic.task import get_tasks
from dao.dbuser import DBUser

router = APIRouter(tags=["profile"])

templates = Jinja2Templates(directory=os.path.join(os.path.dirname("main.py"), "templates"))

@router.get("/profile/{login}", response_class=HTMLResponse)
async def profile_g(request: Request, login: str, data: TokenPayload=Depends(security.access_token_required)):
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    all_projects = await get_projects(user[1], 1)
    len_all_tasks = 0
    len_stop_tasks = 0
    len_active_tasks = 0
    len_passive_tasks = 0
    if len(all_projects) > 0:
        len_all_tasks = sum([len(await get_tasks(login, i[0][1])) for i in all_projects])
        for i in all_projects:
            for i in await get_tasks(login, i[0][1]):
                if i[3] in ["start", "pause"]:
                    len_active_tasks += 1
                if i[3] == "passive":
                    len_passive_tasks += 1
                if i[3] == "stop":
                    len_stop_tasks += 1
    return templates.TemplateResponse(name="profile.html", request=request, context={"login": user[1],
    "len_all_projects": len(all_projects), "len_all_tasks": len_all_tasks,
    "len_stop_projects": len([i for i in all_projects if i[1] == "Завершенный"]),
    "len_active_projects": len([i for i in all_projects if i[1] == "Активный"]),
    "len_passive_projects": len([i for i in all_projects if i[1] == "Пассивный"]),
    "len_stop_tasks": len_stop_tasks,
    "len_active_tasks": len_active_tasks,
    "len_passive_tasks": len_passive_tasks
    })


@router.get("/exit/{login}")
async def exit_g(request: Request, login: str, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    response = RedirectResponse(url="/login/0", status_code=303)
    security.unset_access_cookies(response)
    return response

@router.get("/update_password/{login}/{error}", response_class=HTMLResponse)
async def update_password_g(request: Request, login: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not(0 <= error <= 5): raise HTTPException(status_code=404, detail="Not found")
    csrf_token = request.cookies.get("csrf_access_token")
    error_all = None
    if error > 0:
        if error == 1:
            error_all = "Длина пароля должна быть не менее 16 символов, не учитывая пробелы слева и справа, пароли не должны совпадать"
        if error == 2:
            error_all = "Пароль должен содержать хотя бы одну букву (русскую или английскую) и цифру одновременно"
        if error == 3:
            error_all = "Пароли совадают"
        if error == 4:
            error_all = "Неверный пароль"
        if error == 5:
            error_all = "Пароль изменён"
    return templates.TemplateResponse(name="update_password.html", request=request, context={"login": user[1], "csrf_token": csrf_token,
    "error": error, "error_all": error_all})

@router.post("/update_password/{login}/{error}")
async def update_password_p(request: Request, login: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not(0 <= error <= 5): raise HTTPException(status_code=404, detail="Not found")
    form = await request.form()
    password = form.get("password")
    password1 = form.get("password1")
    update_password_f = await update_password(user[1], password, password1)
    if update_password_f == True:
        return RedirectResponse(url=f"/update_password/{user[1]}/5", status_code=303)
    else:
        error_g = update_password_f.get("code")
        if error_g:
            return RedirectResponse(url=f"/update_password/{user[1]}/{error_g}", status_code=303)
        else:
            return RedirectResponse(url=f"/update_password/{user[1]}/0", status_code=303)

@router.get("/update_login/{login}/{error}", response_class=HTMLResponse)
async def update_login_g(request: Request, login: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not(0 <= error <= 5): raise HTTPException(status_code=404, detail="Not found")
    error_all = None
    if error > 0:
        if error == 1:
            error_all = "Длина пароля должна быть не менее 16 символов, длина логина не менее 4 символов, не учитывая пробелы слева и справа"
        if error == 2:
            error_all = "Пароль должен содержать хотя бы одну букву (русскую или английскую) и цифру одновременно"
        if error == 3:
            error_all = "Неверный пароль"
        if error == 4:
            error_all = "Логин используется другим пользователем"
        if error == 5:
            error_all = "Логин изменён"
    csrf_token = request.cookies.get("csrf_access_token")
    return templates.TemplateResponse(name="update_login.html", request=request, context={"login": user[1], "csrf_token": csrf_token,
    "error": error, "error_all": error_all})

@router.post("/update_login/{login}/{error}", response_class=HTMLResponse)
async def update_login_p(request: Request, login: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not(0 <= error <= 5): raise HTTPException(status_code=404, detail="Not found")
    form = await request.form()
    password = form.get("password")
    login_ = form.get("login")
    update_login_f = await update_login(user[1], password, login_)
    if update_login_f == True:
        response = RedirectResponse(url=f"/update_login/{login_.strip()}/5", status_code=303)
        security.unset_access_cookies(response)
        token = security.create_access_token(uid=login_.strip())
        security.set_access_cookies(token, response)
        return response
    else:
        error_g = update_login_f.get("code")
        if error_g:
            return RedirectResponse(url=f"/update_login/{user[1]}/{error_g}", status_code=303)
        else:
            return RedirectResponse(url=f"/update_login/{user[1]}/0", status_code=303)

@router.get("/delete_profile/{login}/{error}", response_class=HTMLResponse)
async def delete_profile_g(request: Request, login: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 3): raise HTTPException(status_code=404, detail="Not found")
    csrf_token = request.cookies.get("csrf_access_token")
    error_all = None
    if error > 0:
        if error == 1:
            error_all = "Длина пароля должна быть не менее 16 символов, не учитывая пробелы слева и справа"
        if error == 2:
            error_all = "Пароль должен содержать хотя бы одну букву (русскую или английскую) и цифру одновременно"
        if error == 3:
            error_all = "Неверный пароль"
    return templates.TemplateResponse(name="delete_profile.html", request=request, context={"login": user[1], "csrf_token": csrf_token,
    "error": error, "error_all": error_all})

@router.post("/delete_profile/{login}/{error}", response_class=HTMLResponse)
async def delete_profile_p(request: Request, login: str, error: int, data: TokenPayload=Depends(security.access_token_required)):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    if login != data.sub: raise HTTPException(status_code=403, detail="No access")
    user = await DBUser.get_user_by_login(data.sub)
    if not user: raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not (0 <= error <= 3): raise HTTPException(status_code=404, detail="Not found")
    form = await request.form()
    password = form.get("password")
    delete_profile_f = await delete_user(user[1], password)
    if delete_profile_f == True:
        response = RedirectResponse(url="/login/0", status_code=303)
        security.unset_access_cookies(response)
        return response
    else:
        error_g = delete_profile_f.get("code")
        if error_g:
            return RedirectResponse(url=f"/delete_profile/{user[1]}/{error_g}", status_code=303)
        else:
            return RedirectResponse(url=f"/delete_profile/{user[1]}/0", status_code=303)
