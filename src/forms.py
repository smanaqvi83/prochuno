"""Form markup for the two site forms (quote desk, reviews).

On Netlify the forms post to Netlify Forms. When the WEB3FORMS_KEY build variable is set
(Cloudflare hosting), they post to Web3Forms, which emails each submission to
info@prochuno.com. The access key is meant to be public in the page.
"""
import html
import os

KEY = os.environ.get('WEB3FORMS_KEY', '').strip()


def form_open(name, thanks_path, attrs=''):
    """Opening <form> tag plus the hidden fields the form service needs.

    thanks_path is the site-absolute path of the confirmation page, e.g. "/thanks.html".
    """
    e = lambda s: html.escape(s, quote=True)
    if KEY:
        return (f'<form {attrs} name="{e(name)}" method="POST" action="https://api.web3forms.com/submit">\n'
                f'<input type="hidden" name="access_key" value="{e(KEY)}">'
                f'<input type="hidden" name="subject" value="ProChuno: {e(name)}">'
                f'<input type="hidden" name="from_name" value="ProChuno website">'
                f'<input type="hidden" name="redirect" value="https://prochuno.com{e(thanks_path)}">'
                f'<input type="hidden" name="form-name" value="{e(name)}">\n'
                f'<p class="hidden-field"><label>Leave this field empty: <input type="checkbox" name="botcheck" tabindex="-1" autocomplete="off"></label></p>')
    return (f'<form {attrs} name="{e(name)}" method="POST" action="{e(thanks_path)}" data-netlify="true" netlify-honeypot="bot-field">\n'
            f'<input type="hidden" name="form-name" value="{e(name)}">\n'
            f'<p class="hidden-field"><label>Leave this field empty: <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>')
