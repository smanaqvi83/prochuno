"""Form backend switch for the review and quote-request forms.

With a Web3Forms access key (env WEB3FORMS_KEY, or "web3forms_key" in src/forms.json)
the forms post to Web3Forms, which works on any host and emails each submission to
the address the key was created with. Without a key they keep the Netlify Forms markup.
The access key is public by design (it only allows sending to that one inbox).
"""
import html
import json
import os

_CFG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'forms.json')


def key():
    k = os.environ.get('WEB3FORMS_KEY', '').strip()
    if not k and os.path.exists(_CFG):
        with open(_CFG) as f:
            k = (json.load(f).get('web3forms_key') or '').strip()
    return k


def form_open(name, attrs, netlify_action, thanks_url, subject):
    """Opening <form> tag plus the hidden fields the chosen backend needs."""
    E = lambda s: html.escape(str(s), quote=True)
    k = key()
    if k:
        return (f'<form {attrs} name="{E(name)}" method="POST" action="https://api.web3forms.com/submit">'
                f'<input type="hidden" name="access_key" value="{E(k)}">'
                f'<input type="hidden" name="subject" value="{E(subject)}">'
                '<input type="hidden" name="from_name" value="ProChuno">'
                f'<input type="hidden" name="redirect" value="{E(thanks_url)}">'
                f'<input type="hidden" name="form-name" value="{E(name)}">'
                '<input type="checkbox" name="botcheck" style="display:none" tabindex="-1" autocomplete="off" aria-hidden="true">')
    return (f'<form {attrs} name="{E(name)}" method="POST" action="{E(netlify_action)}" data-netlify="true" netlify-honeypot="bot-field">'
            f'<input type="hidden" name="form-name" value="{E(name)}">')
