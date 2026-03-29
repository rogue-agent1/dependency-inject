#!/usr/bin/env python3
"""DI container: constructor injection, singletons, scopes, auto-wiring."""
import sys, inspect

class Container:
    def __init__(self):
        self.bindings = {}; self.singletons = {}; self.instances = {}
    def bind(self, interface, impl, singleton=False):
        self.bindings[interface] = {"impl":impl,"singleton":singleton}
    def instance(self, interface, obj):
        self.instances[interface] = obj
    def resolve(self, interface):
        if interface in self.instances: return self.instances[interface]
        if interface in self.singletons: return self.singletons[interface]
        binding = self.bindings.get(interface)
        if not binding: raise Exception(f"No binding for {interface}")
        impl = binding["impl"]
        # Auto-wire constructor dependencies
        if callable(impl):
            sig = inspect.signature(impl)
            args = {}
            for name, param in sig.parameters.items():
                if param.annotation != inspect.Parameter.empty:
                    args[name] = self.resolve(param.annotation)
            obj = impl(**args)
        else: obj = impl
        if binding.get("singleton"):
            self.singletons[interface] = obj
        return obj

class Logger:
    def log(self, msg): return f"[LOG] {msg}"

class Database:
    def __init__(self, logger: Logger = None): self.logger = logger; self.connected = True
    def query(self, sql): 
        if self.logger: self.logger.log(f"SQL: {sql}")
        return [{"id":1,"name":"test"}]

class UserService:
    def __init__(self, db: Database = None): self.db = db
    def get_user(self, uid): return self.db.query(f"SELECT * FROM users WHERE id={uid}")

def main():
    container = Container()
    container.bind(Logger, Logger, singleton=True)
    container.bind(Database, Database, singleton=True)
    container.bind(UserService, UserService)
    svc = container.resolve(UserService)
    result = svc.get_user(1)
    print(f"  User: {result}")
    print(f"  Logger singleton: {container.resolve(Logger) is container.resolve(Logger)}")
    print(f"  DB singleton: {container.resolve(Database) is container.resolve(Database)}")

if __name__ == "__main__": main()
