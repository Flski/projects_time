from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import os
from security.security import security
from logic.login import registration, login

router = APIRouter(tags=["login"])

templates = Jinja2Templates(directory=os.path.join(os.path.dirname("main.py"), "templates"))

@router.get("/")
async def main_g():
    response = RedirectResponse(url="/login/0", status_code=303)
    security.unset_access_cookies(response)
    return response

@router.get("/login/{error}", response_class=HTMLResponse)
async def login_g(request: Request, error: int):
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not(0 <= error <= 3): raise HTTPException(status_code=404, detail="Not found")
    error_all = None
    if error > 0:
        if error == 1:
            error_all = "Длина логина должна быть не менее 4 символов, длина пароля должна быть не менее 16 символов, не учитывая пробелы слева и справа"
        if error == 2:
            error_all = "Пароль должен содержать хотя бы одну букву (русскую или английскую) и цифру одновременно"
        if error == 3:
            error_all = "Неверный логин или пароль"
    response = templates.TemplateResponse(name="login.html", request=request, context={"error": error, "error_all": error_all})
    security.unset_access_cookies(response)
    return response

@router.post("/login/{error}")
async def login_p(request: Request, error: int):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not(0 <= error <= 3): raise HTTPException(status_code=404, detail="Not found")
    form = await request.form()
    login_ = form.get("login")
    password_ = form.get("password")
    login_f = await login(login_, password_)
    if login_f == True:
        response = RedirectResponse(url=f"/profile/{login_.strip()}", status_code=303)
        token = security.create_access_token(uid=login_.strip())
        security.unset_access_cookies(response)
        security.set_access_cookies(token, response)
        return response
    else:
        error_g = login_f.get("code")
        if error_g:
            response = RedirectResponse(url=f"/login/{error_g}", status_code=303)
        else:
            response = RedirectResponse(url="/login/0", status_code=303)
        security.unset_access_cookies(response)
        return response

@router.get("/registration/{error}", response_class=HTMLResponse)
async def registration_g(request: Request, error: int):
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not(0 <= error <= 4): raise HTTPException(status_code=404, detail="Not found")
    error_all = None
    if error > 0:
        if error == 1:
            error_all = "Длина логина должна быть не менее 4 символов, длина пароля должна быть не менее 16 символов, не учитывая пробелы слева и справа, пароли должны совпадать"
        if error == 2:
            error_all = "Пароль должен содержать хотя бы одну букву (русскую или английскую) и цифру одновременно"
        if error == 3:
            error_all = "Логин используется другим пользователем"
        if error == 4:
            error_all = "Учётная запись создана"
    response = templates.TemplateResponse(name="registration.html", request=request, context={"error": error, "error_all": error_all})
    security.unset_access_cookies(response)
    return response

@router.post("/registration/{error}")
async def registration_p(request: Request, error: int):
    if request.headers.get("sec-fetch-site") != "same-origin": raise HTTPException(status_code=403, detail="No access")
    if type(error) != int: raise HTTPException(status_code=404, detail="Not found")
    if not(0 <= error <= 4): raise HTTPException(status_code=404, detail="Not found")
    form = await request.form()
    login_ = form.get("login")
    password_ = form.get("password")
    password1_ = form.get("password1")
    registration_f = await registration(login_, password_, password1_)
    if registration_f == True:
        response = RedirectResponse(url="/registration/4",  status_code=303)
    else:
        error_g = registration_f.get("code")
        if error_g:
            response = RedirectResponse(url=f"/registration/{error_g}", status_code=303)
        else:
            response = RedirectResponse(url="/registration/0", status_code=303)
    security.unset_access_cookies(response)
    return response
