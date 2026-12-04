from jinja2 import Environment
from deskapp.i18n import translate

def environment(**options):
    env = Environment(**options)
    env.globals.update(t=translate)
    return env
