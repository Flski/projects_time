from dao.dbproject import DBProject
from dao.dbuser import DBUser
from dao.dbtask import DBTask
import datetime

async def get_projects(login, srt, flr=None):
    user = await DBUser.get_user_by_login(login)
    if not user: return {"error": "Пользователя не существует"}
    projects = await DBProject.get_projects_by_user_id(user[0])
    if not projects: return []
    else:
        res = []
        for i in projects:
            tasks = await DBTask.get_tasks_by_project_id(i[0])
            if tasks:
                if len([i for i in tasks if i[3] in ("start", "pause")]) > 0:
                   res.append([i, "Активный"])
                   continue
                if len([i for i in tasks if i[3] == "passive"]) == len(tasks):
                    res.append([i, "Пассивный"])
                    continue
                if len([i for i in tasks if i[3] == "stop"]) == len(tasks):
                    res.append([i, "Завершённый"])
                    continue
                if len([i for i in tasks if i[3] == "passive"]) > 0:
                    if (len([i for i in tasks if i[3] == "stop"]) + len([i for i in tasks if i[3] == "passive"])) == len(tasks):
                        res.append([i, "Активный"])
                        continue
            else: res.append([i, "Пассивный"])
        if flr == 1:
            res = [i for i in res if i[1] == "Активный"]
        if flr == 2:
            res = [i for i in res if i[1] == "Пассивный"]
        if flr == 3:
            res = [i for i in res if i[1] == "Завершённый"]
        if srt == 1:
            res = sorted(res, key=lambda x: datetime.datetime.fromisoformat(x[0][3]), reverse=False)
        if srt == 2:
            res = sorted(res, key=lambda x: datetime.datetime.fromisoformat(x[0][3]), reverse=True)
        return res

async def get_project(login, project_id):
    user = await DBUser.get_user_by_login(login)
    if not user: return {"error": "Пользователя не существует"}
    project = await DBProject.get_project_by_id(project_id)
    if project == None: return {"error": "Проекта не существует"}
    else:
        if project[-1] != user[0]: return {"error": "Проекта не существует"}
        else:
            return project

async def delete_project(login, project_id):
    user = await DBUser.get_user_by_login(login)
    if not user: return {"error": "Пользователя не существует"}
    project = await DBProject.get_project_by_id(project_id)
    if project == None:
        return {"error": "Проекта не существует"}
    else:
        if project[-1] != user[0]:
            return {"error": "Проекта не существует"}
        else:
            if await DBProject.delete_project_by_id(project[0]):
                return True

async def add_project(login, name, created_at=None, description=None):
    user = await DBUser.get_user_by_login(login)
    if not user: return {"error": "Пользователя не существует"}
    dct = {}
    tz = datetime.timezone(datetime.timedelta(hours=3), name="MSC")
    if 1 <= len(name.strip()) <= 100:
        dct["user_id"] = user[0]
        dct["name"] = name.strip()
        if created_at:
            try:
                datetime_now = str(datetime.datetime.now(tz))[:19]
                if int(created_at.strip()[:4]) <= int(datetime_now.strip()[:4]) \
                and 1 <= int(created_at.strip()[5:7]) <= 12 and 1 <= int(created_at.strip()[8:10]) <= 31 and\
                0 <= int(created_at.strip()[11:13]) <= 23 and 0 <= int(created_at.strip()[14:16]) <= 60 and 0 <= int(created_at.strip()[17:19]) <= 60:
                    if datetime.datetime.fromisoformat(created_at.strip()) <= datetime.datetime.fromisoformat(datetime_now):
                        dct["created_at"] = created_at.strip()
                    else: return {"error": "Дата и время должны соответсвовать формату ГГГГ-ММ-ДД ЧЧ:ММ", "code": 4}
                else: return {"error": "Дата и время должны соответсвовать формату ГГГГ-ММ-ДД ЧЧ:ММ", "code": 4}
            except: return {"error": "Дата и время должны соответсвовать формату ГГГГ-ММ-ДД ЧЧ:ММ", "code": 4}
        else: dct["created_at"] = str(datetime.datetime.now(tz))[:19]
        if description:
            if len(description) <= 10000:
                dct["description"] = description
            else: return {"error": "Описание не должно превышать 10000 символов", "code": 3}
        if await DBProject.add_project(dct):
            return True
        else: return {"error": "Проект с данным названием уже существует", "code": 2}
    else: return {"error": "Название должно быть от 1 до 100 символов", "code": 1}

async def update_project(login, project_id, name=None, created_at=None, description=None):
    user = await DBUser.get_user_by_login(login)
    if not user: return {"error": "Пользователя не существует"}
    project = await DBProject.get_project_by_id(project_id)
    tz = datetime.timezone(datetime.timedelta(hours=3), name="MSC")
    if project == None:
        return {"error": "Проекта не существует"}
    else:
        if project[-1] != user[0]:
            return {"error": "Проекта не существует"}
        else:
            dct = {}
            dct["user_id"] = user[0]

            if name.strip() == project[1] and created_at.strip() == project[3] and description == project[2]:
                return {"error": "Необходимо изменить минимум 1 поле", "code": 5}

            if name.strip() != project[1]:
                if 1 <= len(name.strip()) <= 100:
                    dct["name"] = name.strip()
                else: return {"error": "Длина названия должна быть от 1 до 100 символов", "code": 4}

            if created_at.strip() != project[3]:
                try:
                    datetime_now = str(datetime.datetime.now(tz))[:19]
                    if int(created_at.strip()[:4]) <= int(datetime_now.strip()[:4]) \
                            and 1 <= int(created_at.strip()[5:7]) <= 12 and 1 <= int(created_at.strip()[8:10]) <= 31 and \
                            0 <= int(created_at.strip()[11:13]) <= 23 and 0 <= int(
                        created_at.strip()[14:16]) <= 60 and 0 <= int(created_at.strip()[17:19]) <= 60:
                        if datetime.datetime.fromisoformat(created_at.strip()) <= datetime.datetime.fromisoformat(
                                datetime_now):
                            tasks_for_project = await DBTask.get_tasks_by_project_id(project[0])
                            if tasks_for_project:
                                for i in tasks_for_project:
                                    if datetime.datetime.fromisoformat(created_at.strip()) > datetime.datetime.fromisoformat(i[4]):
                                        return {
                                            "error": "Дата и время должны соответсвовать формату ГГГГ-ММ-ДД ЧЧ:ММ",
                                            "code": 3}
                            dct["created_at"] = created_at.strip()
                        else:
                            return {"error": "Дата и время должны соответсвовать формату ГГГГ-ММ-ДД ЧЧ:ММ", "code": 3}
                    else:
                        return {"error": "Дата и время должны соответсвовать формату ГГГГ-ММ-ДД ЧЧ:ММ", "code": 3}
                except:
                    return {"error": "Дата и время должны соответсвовать формату ГГГГ-ММ-ДД ЧЧ:ММ", "code": 3}

            if description != project[2]:
                if len(description) <= 10000:
                    dct["description"] = description
                else: return {"error": "Описание не должно превышать 10000 символов", "code": 2}

            if await DBProject.update_project_by_id(project[0], dct):
                return True
            else: return {"error": "Проект с данным названием уже существует", "code": 1}
