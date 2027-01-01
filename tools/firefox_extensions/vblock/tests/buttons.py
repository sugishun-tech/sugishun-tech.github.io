"""Exercise filter list controls with external requests blocked by the test proxy."""
import tempfile
from pathlib import Path

from firefox import ID, XPI, browser, dashboard, message, until


def test():
    with tempfile.TemporaryDirectory() as temp, browser(Path(temp)) as fx:
        assert fx.install(XPI) == ID
        base = dashboard(fx, ID, True)
        fx.navigate(base+'dashboard.html#3p-filters.html')

        def ui(code):
            return fx.script("""
                const d = document.querySelector('#iframe').contentDocument;
                const q = s => d.querySelector(s);
                const enabled = b => !b.disabled && !b.classList.contains('disabled')
                    && d.defaultView.getComputedStyle(b).pointerEvents !== 'none';
                const a = q('#buttonApply'), u = q('#buttonUpdate');
            """ + code)

        until(lambda: ui("return !!q('#lists [data-role=leaf]')"))
        assert ui("return !enabled(a) && !enabled(u)")
        ui("""q('[data-role=import] .listname').click();
            const t=q('[data-role=import] textarea');
            t.value="https://example.invalid/list.txt";
            t.dispatchEvent(new d.defaultView.Event("input",{bubbles:true}));""")
        assert ui("return enabled(a)")
        ui("q('[data-role=import] .listname').click()")
        assert ui("return !enabled(a)")
        ui("q('[data-role=import] .listname').click()")
        assert ui("return enabled(a)")
        ui("q('[data-role=import] .listname').click()")
        assert ui("return !enabled(a)")
        ui("q('[data-role=import] textarea').value=''")
        original = message(fx, 'getLists')['parseCosmeticFilters']
        ui("q('#parseCosmeticFilters').click()")
        assert ui("return enabled(a)")
        # Drop one selection request and verify that the user can retry.
        ui("""const m=d.defaultView.vAPI.messaging, send=m.send;
            m.send=function(channel,msg) {
                if (msg.what !== "applyFilterListSelection") return send.call(this,channel,msg);
                m.send=send;
                return Promise.resolve(undefined);
            };
            a.click();""")
        until(lambda: ui("return enabled(a)"))
        ui("a.click(); a.click()")
        until(lambda: ui("return !enabled(a) && !d.body.classList.contains('working') && !d.defaultView.hasUnsavedData()"))
        assert message(fx, 'getLists')['parseCosmeticFilters'] != original
        ui("q('#allowRemoteLists').click()")
        until(lambda: ui("return !q('#allowRemoteLists').disabled"))
        ui("""q("#lists").querySelectorAll(".obsolete").forEach(e=>e.classList.remove("obsolete"));
            q("#parseCosmeticFilters").dispatchEvent(new d.defaultView.Event("change"))""")
        assert ui("return enabled(u)")
        ui("q('#parseCosmeticFilters').click(); u.click(); u.click()")
        until(lambda: ui("return d.body.classList.contains('updating')"))
        until(lambda: ui("return enabled(u)"), 60)
        ui("q('#allowRemoteLists').click()")
        until(lambda: ui("return !q('#allowRemoteLists').disabled && !enabled(u)"))
        assert message(fx, 'getLists')['parseCosmeticFilters'] == original
        print('Buttons passed')


if __name__ == '__main__':
    test()
