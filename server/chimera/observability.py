from __future__ import annotations 

import logging 
import sys 
import time 
from typing import Callable ,Awaitable 

import structlog 
from aiohttp import web 
from prometheus_client import CONTENT_TYPE_LATEST ,Counter ,Histogram ,generate_latest 

try :
    from opentelemetry import trace 
    from opentelemetry .exporter .otlp .proto .grpc .trace_exporter import OTLPSpanExporter 
    from opentelemetry .instrumentation .aiohttp_server import AioHttpServerInstrumentor 
    from opentelemetry .sdk .resources import SERVICE_NAME ,Resource 
    from opentelemetry .sdk .trace import TracerProvider 
    from opentelemetry .sdk .trace .export import BatchSpanProcessor 
    HAS_OPENTELEMETRY =True 
except ImportError :
    HAS_OPENTELEMETRY =False 

REQUEST_LATENCY =Histogram (
"http_request_duration_seconds",
"HTTP Request duration in seconds",
["method","path","status"],
)

REQUEST_COUNT =Counter (
"http_requests_total",
"Total HTTP requests",
["method","path","status"],
)

def configure_structlog ()->None :
    logging .basicConfig (
    format ="%(message)s",
    stream =sys .stdout ,
    level =logging .INFO ,
    )

    structlog .configure (
    processors =[
    structlog .contextvars .merge_contextvars ,
    structlog .processors .add_log_level ,
    structlog .processors .StackInfoRenderer (),
    structlog .dev .set_exc_info ,
    structlog .processors .TimeStamper (fmt ="iso"),
    structlog .processors .JSONRenderer (),
    ],
    logger_factory =structlog .stdlib .LoggerFactory (),
    wrapper_class =structlog .stdlib .BoundLogger ,
    cache_logger_on_first_use =True ,
    )

def configure_tracing (app :web .Application )->None :
    if not HAS_OPENTELEMETRY :
        logging .warning ("OpenTelemetry not installed, tracing disabled")
        return 

    resource =Resource (attributes ={
    SERVICE_NAME :"chimera-c2-server"
    })

    provider =TracerProvider (resource =resource )
    processor =BatchSpanProcessor (OTLPSpanExporter ())
    provider .add_span_processor (processor )
    trace .set_tracer_provider (provider )

    AioHttpServerInstrumentor ().instrument_app (app )

async def metrics_handler (request :web .Request )->web .Response :
    data =generate_latest ()
    return web .Response (
    body =data ,
    content_type =CONTENT_TYPE_LATEST ,
    )

@web .middleware 
async def observability_middleware (
request :web .Request ,
handler :Callable [[web .Request ],Awaitable [web .Response ]],
)->web .Response :
    start_time =time .time ()
    method =request .method 
    path =request .path 

    structlog .contextvars .clear_contextvars ()
    structlog .contextvars .bind_contextvars (
    method =method ,
    path =path ,
    remote =request .remote ,
    )

    try :
        response =await handler (request )
        status =response .status 
        duration =time .time ()-start_time 

        REQUEST_COUNT .labels (method ,path ,status ).inc ()
        REQUEST_LATENCY .labels (method ,path ,status ).observe (duration )

        logger =structlog .get_logger ()
        logger .info (
        "request_processed",
        status =status ,
        duration =duration ,
        )
        return response 

    except Exception as e :
        duration =time .time ()-start_time 
        REQUEST_COUNT .labels (method ,path ,500 ).inc ()
        REQUEST_LATENCY .labels (method ,path ,500 ).observe (duration )

        logger =structlog .get_logger ()
        logger .exception ("request_failed",duration =duration )
        raise e 

def setup_observability (app :web .Application )->None :
    configure_structlog ()
    configure_tracing (app )
    app .router .add_get ("/metrics",metrics_handler )
    app .middlewares .append (observability_middleware )
