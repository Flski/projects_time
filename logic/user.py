from dao.dbuser import DBUser
from security.password_hash import password_hash_f

async def update_password(login, password, new_password):
    user = await DBUser.get_user_by_login(login.strip())
    if user:
        if 16 <= len(new_password.strip()) <= 10000 and 16 <= len(password.strip()) <= 10000:
            s1 = [i for i in password.strip() if i in "йёцукенгшщзхъфывапролджэячсмитьбюabcdefghijklmnopqrstuvwxyzA"
            "BCDEFGHIJKLMNOPQRSTUVWXYZЙЁЦУКЕНГШЩЗХЪФЫВАПРОЛДЖЭЯЧСМИТЬБЮ"]
            d1 = [i for i in password.strip() if i in "0123456789"]
            s2 = [i for i in new_password.strip() if i in "йёцукенгшщзхъфывапролджэячсмитьбюabcdefghijklmnopqrstuvwxy"
            "ABCDEFGHIJKLMNOPQRSTUVWXYZЙЁЦУКЕНГШЩЗХЪФЫВАПРОЛДЖЭЯЧСМИТЬБЮ"]
            d2 = [i for i in new_password.strip() if i in "0123456789"]
            if len(s1) >= 1 and len(d1) >= 1 and len(s2) >= 1 and len(d2) >= 1:
                if password.strip() != new_password.strip():
                    if password_hash_f.verify(hash=user[-1], password=password.strip()) \
                    and not password_hash_f.verify(hash=user[-1], password=new_password.strip()):
                        hash = password_hash_f.hash(new_password.strip())
                        if await DBUser.update_user_by_id(user[0], hash):
                            return True
                        else:
                            return {"error": "Ошибка изменения пароля"}
                    else:
                        return {"error": "Неверный пароль", "code": 4}
                else:
                    return {"error": "Пароли совадают", "code": 3}
            else:
                return {"error": "Пароль должен содержать хотя бы одну букву и цифру одновременно", "code": 2}
        else:
            return {"error": "Длина пароля должна быть не менее 16 символов, пароли не должны совпадать", "code": 1}
    else:
        return {"error": "Пользователя не существует"}

async def update_login(login, password, new_login):
    user = await DBUser.get_user_by_login(login)
    if user:
        if 16 <= len(password.strip()) <= 10000 and 4 <= len(new_login.strip()) <= 100:
            s = [i for i in password.strip() if i in "йёцукенгшщзхъфывапролджэячсмитьбюabcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZЙЁЦУКЕНГШЩЗХЪФЫВАПРОЛДЖЭЯЧСМИТЬБЮ"]
            d = [i for i in password.strip() if i in "0123456789"]
            if len(s) >= 1 and len(d) >= 1:
                if password_hash_f.verify(hash=user[2], password=password.strip()):
                    if not await DBUser.get_user_by_login(new_login.strip()):
                        if await DBUser.update_user_by_id1(user[0], new_login):
                            return True
                        else: return {"error": "Логин занят", "code": 4}
                    else: return {"error": "Логин занят", "code": 4}
                else: return {"error": "Неверный пароль", "code": 3}
            else: return {"error": "Пароль должен содержать хотя бы одну букву и цифру одновременно", "code": 2}
        else: return {"error": "Длина пароля должна быть не менее 16 символов, длина логина не менее 4 символов", "code": 1}
    else: return {"error": "Пользователя не существует"}

async def delete_user(login, password):
    user = await DBUser.get_user_by_login(login.strip())
    if user:
        if 16 <= len(password.strip()) <= 10000:
            s = [i for i in password.strip() if i in "йёцукенгшщзхъфывапролджэячсмитьбюabcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZЙЁЦУКЕНГШЩЗХЪФЫВАПРОЛДЖЭЯЧСМИТЬБЮ"]
            d = [i for i in password.strip() if i in "0123456789"]
            if len(s) >= 1 and len(d) >= 1:
                if password_hash_f.verify(hash=user[-1], password=password.strip()):
                    if await DBUser.delete_user_by_id(user[0]):
                        return True
                    else: return {"error": "Ошибка удаления учётной записи"}
                else: return {"error": "Неверный пароль", "code": 3}
            else: return {"error": "Пароль должен содержать хотя бы одну букву и цифру одновременно", "code": 2}
        else:  return {"error": "Длина пароля должна быть не менее 16 символов", "code": 1}
    else: return {"error": "Пользователя не существует"}
