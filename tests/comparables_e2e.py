"""Comprueba alternativas por ejercicio en editor y sesión, sobre dist/."""
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'dist')))
threading.Thread(target=server.serve_forever,daemon=True).start()
SNAPSHOT='''async () => {
 const db=await new Promise(ok=>{const r=indexedDB.open('gym-log-v2');r.onsuccess=()=>ok(r.result)});
 const all=async name=>await new Promise(ok=>{const r=db.transaction(name).objectStore(name).getAll();r.onsuccess=()=>ok(r.result)});
 const out={sets:await all('setLogs'),days:await all('planDays'),exercises:await all('exercises')};db.close();return out;
}'''
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch();page=browser.new_page(viewport={'width':390,'height':844});errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.goto(f'http://127.0.0.1:{server.server_port}/',wait_until='networkidle')
        page.get_by_role('button',name='Planes',exact=True).click()
        page.get_by_role('button',name='Intermedio · 3 días V1 Consultar rutina',exact=True).click()
        page.get_by_role('button',name='Agregar a mis planes',exact=True).click()
        page.get_by_role('heading',name='Contenido',exact=True).wait_for()
        page.get_by_role('button',name='Importar plan',exact=True).click()
        page.get_by_role('button',name='Editar',exact=True).first.click()
        page.locator('[data-bloque="0"] .bloque-h button').first.click()
        page.get_by_role('button',name='Cambiar',exact=True).first.click()
        dialog=page.get_by_role('dialog')
        expect(dialog.get_by_role('button',name='Exercise Comparables',exact=True)).to_have_attribute('aria-pressed','true')
        expect(dialog.locator('.list button')).to_have_count(5)
        expect(dialog.get_by_role('button',name='Sentadilla con barra',exact=True)).to_have_count(0)
        dialog.get_by_role('button',name='Todos los ejercicios',exact=True).click()
        dialog.get_by_role('button',name='Filtrar ejercicios',exact=True).click()
        expect(dialog.get_by_role('button',name='Pecho',exact=True)).to_be_visible()
        expect(dialog.get_by_role('button',name='Espalda',exact=True)).to_be_visible()
        dialog.get_by_role('button',name='Exercise Comparables',exact=True).click()
        expect(dialog.locator('.list button')).to_have_count(5)
        dialog.get_by_role('button',name='Cerrar',exact=True).click()
        page.get_by_role('button',name='Volver',exact=True).click()
        page.reload(wait_until='networkidle');page.get_by_role('button',name='Empezar',exact=True).click()
        page.get_by_role('button',name='Saltear y empezar',exact=True).click()
        page.locator('[data-bloque="1"] .bloque-h button').first.click()
        page.get_by_role('button',name='Cambiar ejercicio',exact=True).first.click()
        expect(dialog.locator('.list button')).to_have_count(5)
        before=page.evaluate(SNAPSHOT)
        # Alternativa existente: reutiliza el catálogo sin duplicar ejercicios.
        dialog.get_by_role('button',name='Press de banca con mancuernas',exact=True).click()
        expect(dialog).to_have_count(0)
        page.get_by_role('button',name='Cambiar ejercicio',exact=True).first.click()
        expect(dialog.get_by_text('Este ejercicio no tiene alternativas definidas.',exact=False)).to_be_visible()
        dialog.get_by_role('button',name='Todos los ejercicios',exact=True).click()
        dialog.get_by_role('textbox',name='Buscar ejercicio',exact=True).fill('Press de banca con barra')
        dialog.get_by_role('button',name='Press de banca con barra',exact=False).first.click()
        page.get_by_role('button',name='Cambiar ejercicio',exact=True).first.click()
        # Una alternativa de la fuente que no existe se agrega una sola vez.
        dialog.get_by_role('button',name='Flat Machine Chest Press',exact=True).click()
        expect(dialog).to_have_count(0)
        after=page.evaluate(SNAPSHOT)
        assert len(after['exercises'])==len(before['exercises'])+1
        assert after['days']==before['days'],'Cambiar en la sesión no modifica el plan'
        new_id=next(e['id'] for e in after['exercises'] if e['nombre']=='Flat Machine Chest Press')
        assert len(after['sets'])==len(before['sets'])
        for a,b in zip(after['sets'],before['sets']):
            if b['bloque']==1:
                assert a['exercise_id']==new_id
                assert {k:v for k,v in a.items() if k!='exercise_id'}=={k:v for k,v in b.items() if k!='exercise_id'}
            else: assert a==b
        assert not errors,errors
        print('ok: comparables específicos, catálogo por categorías, alternativa existente y nueva, series y plan conservados.')
        browser.close()
finally:
    server.shutdown()
