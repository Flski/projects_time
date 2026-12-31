from dao.dbtask import DBTask
from dao.dbproject import DBProject
from dao.dbuser import DBUser
from dao.dbtimelog import DBTimelog
import datetime

async def start(login, project_id, task_id):
        user = await DBUser.get_user_by_login(login)
        if not user: return {"error": "Пользователя не существует"}
        project = await DBProject.get_project_by_id(project_id)
        if project == None: return {"error": "Проекта не существует"}
        if project[-1] != user[0]: return {"error": "Проекта не существует"}

        task = await DBTask.get_task_by_id(task_id)
        if task == None: return {"error": "Задачи не существует"}
        if task[-1] != project[0]: return {"error": "Задачи не существует"}
        dct = {}
        dct1 = {}
        tz = datetime.timezone(datetime.timedelta(hours=3), name="MSC")
        if task[3] in ("passive", "pause"):
            dct["task_id"] = task[0]
            dct["datetime_start"] = str(datetime.datetime.now(tz))[:19]
            if await DBTimelog.add_time_log(dct):
                dct1["status"] = "start"
                dct["duration"] = ""
                dct["comment"] = ""
                if await DBTask.update_task_by_id(task[0], dct1):
                    return True
        else: return {"error": "Задача уже была запущена или завершена"}

async def pause(login, project_id, task_id):
            user = await DBUser.get_user_by_login(login)
            if not user: return {"error": "Пользователя не существует"}
            project = await DBProject.get_project_by_id(project_id)
            if project == None: return {"error": "Проекта не существует"}
            if project[-1] != user[0]: return {"error": "Проекта не существует"}

            task = await DBTask.get_task_by_id(task_id)
            if task == None: return {"error": "Задачи не существует"}
            if task[-1] != project[0]: return {"error": "Задачи не существует"}
            dct = {}
            dct1 = {}
            tz = datetime.timezone(datetime.timedelta(hours=3), name="MSC")
            if task[3] == "start":
                dct["datetime_end"] = str(datetime.datetime.now(tz))[:19]
                timelogs = await DBTimelog.get_time_logs_by_task_id(task[0])
                if timelogs:
                    last_timelog = timelogs[-1]
                    duration = str(
                        datetime.datetime.fromisoformat(dct.get("datetime_end")) - datetime.datetime.fromisoformat(
                            last_timelog[1]))
                    if "days" in duration:
                        duration = duration.replace(" days", "")
                        duration = "Дни: " + duration
                    if "day" in duration:
                        duration = duration.replace(" day", "")
                        duration = "Дни: " + duration
                    dct["duration"] = duration
                    dct["comment"] = ""

                    if await DBTimelog.update_time_log_by_id(last_timelog[0], dct):
                        dct1["status"] = "pause"
                        if await DBTask.update_task_by_id(task[0], dct1):
                            return True
            return {"error": "Задача не запущена"}

async def stop(login, project_id, task_id):
            user = await DBUser.get_user_by_login(login)
            if not user: return {"error": "Пользователя не существует"}
            project = await DBProject.get_project_by_id(project_id)
            if project == None: return {"error": "Проекта не существует"}
            if project[-1] != user[0]: return {"error": "Проекта не существует"}

            task = await DBTask.get_task_by_id(task_id)
            if task == None: return {"error": "Задачи не существует"}
            if task[-1] != project[0]: return {"error": "Задачи не существует"}
            dct = {}
            dct1 = {}
            tz = datetime.timezone(datetime.timedelta(hours=3), name="MSC")
            if task[3] != "stop":
                timelogs = await DBTimelog.get_time_logs_by_task_id(task[0])
                if timelogs:
                    last_timelog = timelogs[-1]
                    if last_timelog[1] and not last_timelog[2]:
                        dct["datetime_end"] = str(datetime.datetime.now(tz))[:19]
                        duration = str(datetime.datetime.fromisoformat(dct.get("datetime_end")) - datetime.datetime.fromisoformat(last_timelog[1]))
                        if "days" in duration:
                            duration = duration.replace(" days", "")
                            duration = "Дни: " + duration
                        if "day" in duration:
                            duration = duration.replace(" day", "")
                            duration = "Дни: " + duration
                        dct["duration"] = duration
                        dct["comment"] = ""
                        await DBTimelog.update_time_log_by_id(last_timelog[0], dct)
                    dct1["status"] = "stop"
                    if await DBTask.update_task_by_id(task[0], dct1):
                        return True
            return {"error": "Задача уже остановлена"}
