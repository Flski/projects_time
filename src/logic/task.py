from dao.dbtask import DBTask
from dao.dbproject import DBProject
from dao.dbuser import DBUser
from dao.dbtimelog import DBTimelog
import datetime

async def get_tasks(login, project_id, srt=None):
    user = await DBUser.get_user_by_login(login)
    if not user: return {"error": "Пользователя не существует"}
    project = await DBProject.get_project_by_id(project_id)
    if project == None: return {"error": "Проекта не существует"}
    if project[-1] != user[0]: return {"error": "Проекта не существует"}
    else:
        tasks = await DBTask.get_tasks_by_project_id(project[0])
        if tasks:
            if srt != None:
                if srt == 1:
                    tasks = sorted(tasks, key=lambda x: datetime.datetime.fromisoformat(x[4]), reverse=False)
                if srt == 2:
                    tasks = sorted(tasks, key=lambda x: datetime.datetime.fromisoformat(x[4]), reverse=True)
        return tasks

async def get_task(login, project_id, task_id):
    user = await DBUser.get_user_by_login(login)
    if not user: return {"error": "Пользователя не существует"}
    project = await DBProject.get_project_by_id(project_id)
    if project == None: return {"error": "Проекта не существует"}
    if project[-1] != user[0]: return {"error": "Проекта не существует"}
    task = await DBTask.get_task_by_id(task_id)
    return task

async def delete_task(login, project_id, task_id):
    user = await DBUser.get_user_by_login(login)
    if not user: return {"error": "Пользователя не существует"}
    project = await DBProject.get_project_by_id(project_id)
    if project == None: return {"error": "Проекта не существует"}
    if project[-1] != user[0]: return {"error": "Проекта не существует"}
    task = await DBTask.get_task_by_id(task_id)
    if task == None: return {"error": "Задачи не существует"}
    if task[-1] != project[0]: return {"error": "Задачи не существует"}
    if await DBTask.delete_task_by_id(task[0]):
        return True

async def add_task(login, project_id, name, created_at=None, description=None, datetime_start=None, datetime_end=None):
        user = await DBUser.get_user_by_login(login)
        if not user: return {"error": "Пользователя не существует"}
        project = await DBProject.get_project_by_id(project_id)
        if project == None: return {"error": "Проекта не существует"}
        if project[-1] != user[0]: return {"error": "Проекта не существует"}

        if 1 <= len(name.strip()) <= 100:
            dct = {}
            dct["name"] = name.strip()
            dct["project_id"] = project[0]
            tz = datetime.timezone(datetime.timedelta(hours=3), name="MSC")

            if created_at.strip():
                try:
                    datetime_now = str(datetime.datetime.now(tz))[:19]
                    if int(created_at.strip()[:4]) <= int(datetime_now.strip()[:4]) \
                            and 1 <= int(created_at.strip()[5:7]) <= 12 and 1 <= int(created_at.strip()[8:10]) <= 31 and \
                            0 <= int(created_at.strip()[11:13]) <= 23 and 0 <= int(created_at.strip()[14:16]) <= 60 and 0 <= int(created_at.strip()[17:19]) <= 60:
                        if datetime.datetime.fromisoformat(project[3]) <= datetime.datetime.fromisoformat(created_at.strip()) <= datetime.datetime.fromisoformat(datetime_now):
                            dct["created_at"] = created_at.strip()
                        else:
                            return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                    else:
                        return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                except:
                    return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
            else:
                dct["created_at"] = str(datetime.datetime.now(tz))[:19]

            if description:
                if len(description) <= 10000:
                    dct["description"] = description
                else:
                    return {"error": "Описание не должно превышать 10000 символов", "code": 4}

            if await DBTask.add_task(dct):
                if not datetime_start.strip() and not datetime_end.strip(): return True
                else:
                    dct1 = {}
                    dct2 = {}
                    task = await DBTask.get_task_by_name(name.strip(), project[0])
                    dct1["task_id"] = task[0]
                    if datetime_end.strip() and not datetime_start.strip():
                        await DBTask.delete_task_by_id(task[0])
                        return {"error": "Дата и время завершения не могут быть введены без"
                        "даты и времени начала", "code": 3}

                    if not datetime_start.strip() and not datetime_end.strip(): dct2["status"] = "passive"
                    if datetime_start.strip() and not datetime_end.strip(): dct2["status"] = "start"
                    if datetime_start.strip() and datetime_end.strip(): dct2["status"] = "stop"

                    if datetime_start.strip():
                        try:
                            datetime_now = str(datetime.datetime.now(tz))[:19]
                            if int(datetime_start.strip()[:4]) <= int(datetime_now.strip()[:4]) \
                            and 1 <= int(datetime_start.strip()[5:7]) <= 12 and 1 <= int(datetime_start.strip()[8:10]) <= 31 and \
                            0 <= int(datetime_start.strip()[11:13]) <= 23 and 0 <= int(datetime_start.strip()[14:16]) <= 60 and 0 <= int(datetime_start.strip()[17:19]) <= 60:
                                if datetime.datetime.fromisoformat(dct["created_at"]) <= datetime.datetime.fromisoformat(datetime_start.strip()) <= datetime.datetime.fromisoformat(datetime_now):
                                    dct1["datetime_start"] = datetime_start.strip()
                                else:
                                    await DBTask.delete_task_by_id(task[0])
                                    return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                            else:
                                await DBTask.delete_task_by_id(task[0])
                                return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                        except:
                            await DBTask.delete_task_by_id(task[0])
                            return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}

                    if datetime_end.strip():
                        try:
                            datetime_now = str(datetime.datetime.now(tz))[:19]
                            if int(datetime_start.strip()[:4]) <= int(datetime_now.strip()[:4]) \
                            and 1 <= int(datetime_end.strip()[5:7]) <= 12 and 1 <= int(datetime_end.strip()[8:10]) <= 31 and \
                            0 <= int(datetime_end.strip()[11:13]) <= 23 and 0 <= int(datetime_end.strip()[14:16]) <= 60 and 0 <= int(datetime_end.strip()[17:19]) <= 60:
                                if datetime.datetime.fromisoformat(datetime_start.strip()) <= datetime.datetime.fromisoformat(datetime_end.strip()) <= \
                                datetime.datetime.fromisoformat(datetime_now):
                                    dct1["datetime_end"] = datetime_end.strip()
                                else:
                                    await DBTask.delete_task_by_id(task[0])
                                    return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                            else:
                                await DBTask.delete_task_by_id(task[0])
                                return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                        except:
                            await DBTask.delete_task_by_id(task[0])
                            return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}

                    if dct1.get("datetime_start") != None and dct1.get("datetime_end") != None:
                        await DBTask.update_task_by_id(task[0], dct2)
                    if dct1.get("datetime_start") != None and dct1.get("datetime_end") == None:
                        await DBTask.update_task_by_id(task[0], dct2)
                    if dct1.get("datetime_start") == None and dct1.get("datetime_end") != None:
                        await DBTask.delete_task_by_id(task[0])
                        return {"error": "Дата и время завершения не могут быть введены без даты и времени начала", "code": 3}
                    if dct1.get("datetime_start") == None and dct1.get("datetime_end") == None:
                        return True

                    if await DBTimelog.add_time_log(dct1):
                        return True

            else: return {"error": "Задача с таким названием уже есть для проекта", "code": 1}
        else: return {"error": "Длина названия должна быть от 1 до 100 символов", "code": 5}


async def update_task(login, project_id, task_id, name, created_at=None, description=None, datetime_start=None, datetime_end=None):
            user = await DBUser.get_user_by_login(login)
            if not user: return {"error": "Пользователя не существует"}
            project = await DBProject.get_project_by_id(project_id)
            if project == None: return {"error": "Проекта не существует"}
            if project[-1] != user[0]: return {"error": "Проекта не существует"}

            task = await DBTask.get_task_by_id(task_id)
            if task == None: return {"error": "Задачи не существует"}
            if task[-1] != project[0]: return {"error": "Задачи не существует"}

            dct = {}
            tz = datetime.timezone(datetime.timedelta(hours=3), name="MSC")

            if name.strip() == task[1] and created_at.strip() == task[4] and description == task[2]:
                time_logs = await DBTimelog.get_time_logs_by_task_id(task[0])
                if time_logs:
                    if datetime_start.strip() and datetime_end.strip():
                        if datetime_start.strip() == time_logs[0][1] and datetime_end.strip() == time_logs[-1][2]:
                            return {"error": "Необходимо изменить минимум 1 поле", "code": 6}
                    if datetime_start.strip() and not datetime_end.strip():
                        if datetime_start.strip() == time_logs[0][1] and time_logs[-1][2] == None:
                            return {"error": "Необходимо изменить минимум 1 поле", "code": 6}
                else:
                    if not datetime_start.strip() and not datetime_end.strip():
                        return {"error": "Необходимо изменить минимум 1 поле", "code": 6}

            if name.strip() != task[1]:
                if 1 <= len(name.strip()) <= 100:
                    dct["name"] = name.strip()
                    dct["project_id"] = project[0]
                else:
                    return {"error": "Длина названия должна быть от 1 до 100 символов", "code": 5}

            if created_at.strip() != task[4]:
                try:
                    datetime_now = str(datetime.datetime.now(tz))[:19]
                    if int(created_at.strip()[:4]) <= int(datetime_now.strip()[:4]) \
                            and 1 <= int(created_at.strip()[5:7]) <= 12 and 1 <= int(created_at.strip()[8:10]) <= 31 and \
                            0 <= int(created_at.strip()[11:13]) <= 23 and 0 <= int(
                        created_at.strip()[14:16]) <= 60 and 0 <= int(created_at.strip()[17:19]) <= 60:
                        if datetime.datetime.fromisoformat(created_at.strip()) <= datetime.datetime.fromisoformat(
                                datetime_now):
                            dct["created_at"] = created_at.strip()
                        else:
                            return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС",
                                    "code": 2}
                    else:
                        return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                except:
                    return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}

            if description != task[2]:
                if len(description) <= 10000:
                    dct["description"] = description
                else:
                    return {"error": "Описание не должно превышать 10000 символов", "code": 4}

            if await DBTask.update_task_by_id(task[0],dct):
                    dct1 = {}
                    dct2 = {}
                    dct1["task_id"] = task[0]

                    if datetime_end.strip() and not datetime_start.strip(): return {"error": "Дата и время завершения не может быть введена без"
                    "даты и времени начала", "code": 3}

                    time_logs = await DBTimelog.get_time_logs_by_task_id(task[0])
                    if time_logs:
                        if datetime_start.strip() == time_logs[0][1] and datetime_end.strip() == time_logs[0][2]: return True

                    if not datetime_start.strip() and not datetime_end.strip(): dct2["status"] = "passive"
                    if datetime_start.strip() and not datetime_end.strip(): dct2["status"] = "start"
                    if datetime_start.strip() and datetime_end.strip(): dct2["status"] = "stop"

                    if datetime_start.strip():
                        try:
                            datetime_now = str(datetime.datetime.now(tz))[:19]
                            if int(datetime_start.strip()[:4]) <= int(datetime_now.strip()[:4]) \
                            and 1 <= int(datetime_start.strip()[5:7]) <= 12 and 1 <= int(datetime_start.strip()[8:10]) <= 31 and \
                            0 <= int(datetime_start.strip()[11:13]) <= 23 and 0 <= int(datetime_start.strip()[14:16]) <= 60 and 0 <= int(datetime_start.strip()[17:19]) <= 60:
                                if datetime.datetime.fromisoformat(datetime_start.strip()) <= datetime.datetime.fromisoformat(datetime_now):
                                    dct1["datetime_start"] = datetime_start.strip()
                                else:
                                    return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                            else:
                                return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                        except:
                            return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}

                    if datetime_end.strip():
                        try:
                            datetime_now = str(datetime.datetime.now(tz))[:19]
                            if int(datetime_start.strip()[:4]) <= int(datetime_now.strip()[:4]) \
                            and 1 <= int(datetime_end.strip()[5:7]) <= 12 and 1 <= int(datetime_end.strip()[8:10]) <= 31 and \
                            0 <= int(datetime_end.strip()[11:13]) <= 23 and 0 <= int(datetime_end.strip()[14:16]) <= 60 and 0 <= int(datetime_end.strip()[17:19]) <= 60:
                                if datetime.datetime.fromisoformat(datetime_start.strip()) <= datetime.datetime.fromisoformat(datetime_end.strip()) <= \
                                datetime.datetime.fromisoformat(datetime_now):
                                    dct1["datetime_end"] = datetime_end.strip()
                                else:
                                    return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                            else:
                                return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}
                        except:
                            return {"error": "Дата и время должны соответствовать формату ГГГГ-ММ-ДД ЧЧ:ММ:СС", "code": 2}

                    if dct1.get("datetime_start") and dct1.get("datetime_end"):
                        await DBTask.update_task_by_id(task[0], dct2)
                    if dct1.get("datetime_start") and not dct1.get("datetime_end"):
                        await DBTask.update_task_by_id(task[0], dct2)
                    if not dct1.get("datetime_start") and dct1.get("datetime_end"):
                        return {"error": "Дата и время завершения не могут быть введены без даты и времени начала", "code": 3}
                    if not dct1.get("datetime_start") and not dct1.get("datetime_end"):
                        if await DBTimelog.delete_time_logs_by_task_id(task[0]):
                            return True
                    if await DBTimelog.delete_time_logs_by_task_id(task[0]):
                        if await DBTimelog.add_time_log(dct1):
                            return True
            else: return {"error": "Задача с данным названием уже есть для проекта", "code": 1}
