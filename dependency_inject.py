#!/usr/bin/env python3
"""Dependency injection container with scopes and lifecycle management."""
import sys, threading, inspect
from collections import defaultdict

class Scope:
    SINGLETON = "singleton"; TRANSIENT = "transient"; SCOPED = "scoped"

class Container:
    def __init__(self):
        self._registry = {}; self._singletons = {}; self._scoped = threading.local()
        self._lock = threading.Lock()

    def register(self, interface, impl, scope=Scope.TRANSIENT, factory=None):
        self._registry[interface] = {"impl": impl, "scope": scope, "factory": factory}

    def resolve(self, interface):
        if interface not in self._registry: raise KeyError(f"Not registered: {interface}")
        entry = self._registry[interface]
        if entry["scope"] == Scope.SINGLETON:
            if interface not in self._singletons:
                with self._lock: self._singletons[interface] = self._create(entry)
            return self._singletons[interface]
        if entry["scope"] == Scope.SCOPED:
            scoped = getattr(self._scoped, "instances", {})
            if interface not in scoped: scoped[interface] = self._create(entry); self._scoped.instances = scoped
            return scoped[interface]
        return self._create(entry)

    def _create(self, entry):
        if entry["factory"]: return entry["factory"](self)
        impl = entry["impl"]
        sig = inspect.signature(impl.__init__) if hasattr(impl, '__init__') else None
        if sig:
            params = {}
            for name, param in sig.parameters.items():
                if name == "self": continue
                if param.annotation != inspect.Parameter.empty and param.annotation in self._registry:
                    params[name] = self.resolve(param.annotation)
            return impl(**params)
        return impl()

    def scope(self):
        return ScopeContext(self)

class ScopeContext:
    def __init__(self, container): self.container = container
    def __enter__(self): self.container._scoped.instances = {}; return self.container
    def __exit__(self, *args): self.container._scoped.instances = {}

def main():
    print("=== Dependency Injection ===\n")
    class Logger:
        def __init__(self): self.logs = []; print("  Logger created")
        def log(self, msg): self.logs.append(msg); print(f"  [LOG] {msg}")
    class Database:
        def __init__(self): print("  Database created")
        def query(self, sql): return f"Result of: {sql}"
    class UserService:
        def __init__(self, logger: Logger = None, db: Database = None):
            self.logger = logger; self.db = db; print("  UserService created")
        def get_user(self, id):
            if self.logger: self.logger.log(f"Getting user {id}")
            return self.db.query(f"SELECT * FROM users WHERE id={id}") if self.db else None

    c = Container()
    c.register(Logger, Logger, Scope.SINGLETON)
    c.register(Database, Database, Scope.TRANSIENT)
    c.register(UserService, UserService, Scope.TRANSIENT)
    print("Resolving UserService:")
    svc = c.resolve(UserService)
    print(f"  {svc.get_user(1)}")
    print("\nSingleton test (same Logger):")
    svc2 = c.resolve(UserService)
    print(f"  Same logger? {svc.logger is svc2.logger}")
    print(f"  Same db? {svc.db is svc2.db}")

if __name__ == "__main__": main()
