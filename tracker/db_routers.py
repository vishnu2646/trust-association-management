# myproject/db_routers.py
class FinanceRouter:
    app_db_map = {
        "kdda": "kdda_db",
        "kddt": "kddt_db",
    }

    def db_for_read(self, model, **hints):
        return self.app_db_map.get(model._meta.app_label, "default")

    def db_for_write(self, model, **hints):
        return self.app_db_map.get(model._meta.app_label, "default")

    def allow_relation(self, obj1, obj2, **hints):
        db1 = self.app_db_map.get(obj1._meta.app_label, "default")
        db2 = self.app_db_map.get(obj2._meta.app_label, "default")
        return db1 == db2  # block relations across DBs

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        if app_label in self.app_db_map:
            return db == self.app_db_map[app_label]
        return db == "default"