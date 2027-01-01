import os

from py4web import URL, Cache, action

cache = Cache(size=1000)


@cache.memoize(expiration=1)
def read_index():
    filename = os.path.join(os.path.dirname(__file__), "static", "index.html")
    with open(filename) as stream:
        return stream.read()


@action("index")
def index():
    html = read_index()
    # relative links break when a url_prefix is visited without a trailing slash
    for name in ("_dashboard", "_documentation", "showcase"):
        html = html.replace(
            f'href="{name}"', f'href="{URL(name, use_appname=False)}"'
        )
    static = URL("static", use_appname=False)
    return html.replace('="/static/', f'="{static}/').replace(
        '="static/', f'="{static}/'
    )
