"""Verifica las 17 plantillas sobre dist/, sin datos personales. Requiere Playwright."""
import json, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
GUIDES=json.loads((ROOT/'src/plan-guides/catalogo.json').read_text())
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'dist')))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for guide in GUIDES:
            source=json.loads((ROOT/f"src/plan-templates/{guide['id']}.json").read_text())
            context=browser.new_context(viewport={'width':390,'height':844},accept_downloads=True)
            page=context.new_page(); errors=[]
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/',wait_until='networkidle')
            page.get_by_role('button',name='Planes',exact=True).click()
            page.get_by_role('button',name=guide['nombre']+' Consultar',exact=False).click()
            for kind,label in [('calentamiento','Calentamiento'),('alternativas','Alternativas')]:
                if any(s['tipo']==kind for s in guide['secciones']):
                    page.get_by_role('button',name=label,exact=True).click()
                    assert page.locator('details').count()>0
            page.get_by_role('button',name='Agregar a mis planes',exact=True).click()
            page.get_by_role('heading',name='Contenido',exact=True).wait_for()
            assert page.locator('.banner.err').count()==0
            page.get_by_role('button',name='Importar plan',exact=True).click()
            page.get_by_role('heading',name='Días · rotan en este orden',exact=True).wait_for()
            with page.expect_download() as downloaded:
                page.get_by_role('button',name='Exportar a archivo',exact=True).click()
            actual=json.loads(Path(downloaded.value.path()).read_text())
            assert actual['plan']['guia_id']==guide['id']
            assert len(actual['dias'])==len(source['dias'])
            for a,d in zip(actual['dias'],source['dias']):
                assert len(a['bloques'])==len(d['bloques'])
                for ab,db in zip(a['bloques'],d['bloques']):
                    assert len(ab['ejercicios'])==len(db['ejercicios'])
                    for ae,de in zip(ab['ejercicios'],db['ejercicios']):
                        expected=de['series'] if isinstance(de['series'],list) else [{'reps':de['reps']}]*de['series']
                        assert ae['series']==expected,(guide['id'],de['ejercicio'],ae['series'],expected)
                        assert ae['notas']==de['notas'],(guide['id'],de['ejercicio'],ae['notas'],de['notas'])
            # Iniciar una sesión y volver desde la guía conserva la sesión activa.
            page.get_by_role('button',name='Volver',exact=True).click() if page.get_by_role('button',name='Volver',exact=True).count() else None
            page.reload(wait_until='networkidle')
            page.get_by_role('button',name='Empezar',exact=True).click()
            page.get_by_role('button',name='Saltear y empezar',exact=True).click()
            page.get_by_role('button',name='Consultar calentamiento y alternativas',exact=True).click()
            page.get_by_role('heading',name=guide['nombre'],exact=True).wait_for()
            page.get_by_role('button',name='Volver',exact=True).click()
            page.get_by_role('button',name='Terminar',exact=True).wait_for()
            assert not errors,errors
            print('ok',guide['id'],len(actual['dias']),'días',flush=True)
            context.close()
        browser.close()
finally:
    server.shutdown()
