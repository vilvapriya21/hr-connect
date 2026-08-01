from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from routers import servicebus

app = FastAPI(title="HR Connect - Service Bus Messaging Console")

app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(servicebus.router)

app = ProxyHeadersMiddleware(app, trusted_hosts="*")
