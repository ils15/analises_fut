"""Teste local das páginas estáticas com Playwright para Python e Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def testar(page, width):
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.set_default_timeout(3500)
    page.goto((ROOT / 'index.html').as_uri())
    assert page.locator('.photos img').evaluate_all('imgs => imgs.every(i => i.naturalWidth > 0)')
    assert page.locator('#bars .stat').count() == 6
    assert '5,39' in page.locator('#bars').inner_text()
    page.locator('.switch button[value=total]').click()
    assert '95' in page.locator('#bars').inner_text()
    field = page.locator('#field')
    for value, shots, goals in [('0', 47, 2), ('1', 98, 5), ('all', 145, 7)]:
        page.select_option('#shooter', value)
        assert page.locator('#dots circle').count() == shots
        assert page.locator('#dots .goal').count() == goals
        field.evaluate("el => el.scrollIntoView({block:'center', behavior:'instant'})")
        assert page.locator('#dots .goal').evaluate_all("""nodes => nodes.every(dot => {
            const r = dot.getBoundingClientRect();
            const clientX = r.x + r.width/2, clientY = r.y + r.height/2;
            document.elementFromPoint(clientX, clientY).dispatchEvent(
                new PointerEvent('pointerdown', {clientX, clientY, bubbles: true}));
            return dot.classList.contains('selected');
        })""")
        detail = page.locator('#shot-detail')
        before = detail.inner_text()
        field.press('ArrowRight')
        assert before != detail.inner_text()
        page.locator('#previous').tap()
        assert before == detail.inner_text()

    for name in ['comparacao', 'indice', 'mapas', 'index']:
        page.locator(f'.main-nav a[href="{name}.html"]').tap()
        page.wait_for_url('**/' + name + '.html')
        assert page.locator('.main-nav').evaluate('el => el.scrollWidth <= el.clientWidth')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if name == 'comparacao':
            totals = page.locator('#running-totals')
            assert 'Mosquera 47' in totals.inner_text() and 'Gómez 98' in totals.inner_text()
            page.locator('#evolucao [value=goals]').tap()
            assert 'Mosquera 2' in totals.inner_text() and 'Gómez 5' in totals.inner_text()
            page.locator('#evolucao [value=xg]').tap()
            assert '3,79' in totals.inner_text() and '5,83' in totals.inner_text()
            page.locator('#play').tap()
            assert page.locator('#month').input_value() == '1'
            page.wait_for_function("document.querySelector('#month').value === '2'")
            page.locator('#play').tap()
            assert page.locator('#play').inner_text() == 'Reproduzir'
            page.locator('#trend').tap()
            assert page.locator('#month-name').inner_text() == 'Jun'
            page.locator('#month').press('End')
            assert page.locator('#month-name').inner_text() == 'Nov'
            assert page.locator('#metrics-body tr').count() == 20
            page.locator('[data-mode=totals]').tap()
            page.locator('#category-filters button').nth(2).tap()
            assert 'por 90' not in page.locator('#metrics-body .metric-name').first.inner_text()
            assert page.locator('#metrics-body tr').count() == 5
        elif name == 'indice':
            assert page.locator('#impact strong').count() == 6
            page.get_by_text('Zerar pesos', exact=True).tap()
            assert page.locator('#zero-warning').is_visible()
            page.locator('input[type=range]').first.press('ArrowRight')
            assert page.locator('#zero-warning').is_hidden()
            assert 'Mosquera +14,84' in page.locator('#impact').inner_text()
            assert '57,42' in page.locator('#live-score').text_content()
        elif name == 'mapas':
            page.locator('a[href="#tatica"]').tap()
            assert page.locator('#duelo canvas').count() == 2
            assert page.locator('#duelo canvas').evaluate_all('cs => cs[0].offsetTop === cs[1].offsetTop')
            page.locator('[data-frame="70"]').tap()
            assert page.locator('#frame').input_value() == '70'
            page.locator('[data-step="-1"]').tap()
            assert page.locator('#frame').input_value() == '69'
            page.select_option('#rate','1')
            page.locator('#run').tap()
            page.wait_for_function("document.querySelector('#frame').value > 75")
            page.locator('#run').tap()
            paused = page.locator('#frame').input_value()
            page.wait_for_timeout(100)
            assert page.locator('#frame').input_value() == paused
            page.locator('[data-frame="131"]').tap()
            assert page.locator('[data-step="1"]').is_disabled()
            assert not page.locator('#footage').get_attribute('src')
            page.check('#with-footage')
            for key in ('dribles', 'passes', 'entradas', 'area', 'longe'):
                page.select_option('#play-type',key)
                page.wait_for_function("footage.readyState >= 2 && !footage.seeking")
                assert page.locator('#frame').input_value() == '0'
                assert page.locator('#footage').get_attribute('src').endswith(key + '.mp4')
                page.locator('[data-frame]').nth(2).tap()
                page.wait_for_function("!footage.seeking && footage.readyState >= 2")
                assert page.evaluate("Math.abs(footage.currentTime*30-document.querySelector('#frame').value)<1")
                assert page.locator('.source-time').evaluate_all(
                    "links => links.every(link => link.href.includes('&t='))")
            page.uncheck('#with-footage')
            assert page.locator('#zone-field button').count() == 9
            page.locator('#zone-field button').last.tap()
            assert 'faixa inferior' in page.locator('#zone-detail').inner_text()
            assert page.locator('.kpi-values').evaluate_all('nodes => nodes.every(n => n.scrollWidth <= n.clientWidth)')
            for anchor in ('videos', 'dribles'):
                page.locator(f'.jumps a[href="#{anchor}"]').tap()
                page.wait_for_function('''id => {
                  const top = document.getElementById(id).getBoundingClientRect().top;
                  return top >= document.querySelector('.site-top').offsetHeight && top < innerHeight;
                }''', arg=anchor)
            page.locator('[data-mode=compare]').tap()
            assert page.locator('.pitch-stage:visible').count() == 2
            for layer, expected in [('success', ['82','50']), ('fail', ['56','110']), ('all', ['138','160'])]:
                page.locator(f'[data-layer={layer}]').tap()
                assert page.locator('[data-corr-total]').all_inner_texts() == expected
                assert ' + ' not in page.locator('.corridor-summary').first.inner_text()
            stage = page.locator('.pitch-stage').first
            stage.press('ArrowRight')
            assert stage.locator('.tooltip.is-visible').count() == 1
            stage.press('Escape')
            assert stage.locator('.tooltip.is-visible').count() == 0
            for tab in page.locator('[role=tab]').all():
                tab.tap()
                assert page.locator('#' + tab.get_attribute('aria-controls')).is_visible()
            page.evaluate("location.hash = 'fontes-footer'")
            page.wait_for_function("document.getElementById('fontes-footer').getBoundingClientRect().top < innerHeight")
    assert not errors, errors
    print(f'{width}px OK')


if __name__ == '__main__':
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for width in (320, 390, 768, 1360):
            page = browser.new_page(viewport={'width': width, 'height': 850},
                                    has_touch=True, reduced_motion='reduce')
            testar(page, width)
            page.close()
        browser.close()
