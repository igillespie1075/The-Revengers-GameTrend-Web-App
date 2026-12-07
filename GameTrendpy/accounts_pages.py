"""Self-contained Jinja pages; no new HTML/static files are needed."""

from __future__ import annotations

from flask import render_template_string


BASE_START = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} · GameTrend</title>
<style>
:root {
    color-scheme: dark;

    --bg: #121622;
    --panel: #20283a;
    --line: #35405a;
    --text: #f4f4f4;
    --muted: #b5bac8;
    --link: #72d6ff;
    --accent: #6d50e6;
    --danger: #ff8d97;
}

* {
    box-sizing: border-box;
}

html {
    overflow-y: scroll;
}

body {
    margin: 0;
    min-height: 100vh;
    background-color: var(--bg);
    color: var(--text);
    font: 16px/1.5 Arial, sans-serif;
}

a {
    color: var(--link);
    text-decoration: none;
}

a:hover {
    text-decoration: underline;
}
header {
    padding: 20px;
    text-align: center;
    background-color: #20283a;
    line-height: normal;
}

header h1 {
    display: block;
    margin-block-start: 0.67em;
    margin-block-end: 0.67em;
    font-size: 2em;
    font-weight: bold;
    line-height: normal;
}

header nav {
    display: block;
    line-height: normal;
}

header nav a {
    margin: 0 12px;
    color: #72d6ff;
    text-decoration: none;
}

header nav a:hover {
    text-decoration: underline;
}
main {
    width: min(90%, 760px);
    margin: 40px auto 80px;
}

.panel {
    padding: 30px;
    background-color: var(--panel);
    border-radius: 10px;
}h1{margin:0 0 6px;font-size:1.8rem}h2{font-size:1.17rem;margin:0 0 14px}.sub,
.hint,
.muted {
    color: var(--muted);
}

.split {
    margin-top: 26px;
    padding-top: 25px;
    border-top: 1px solid var(--line);
}

.stat,
.submission {
    padding: 16px;
    background-color: var(--bg);
    border: 1px solid var(--line);
    border-radius: 10px;
}

.notice {
    margin: 14px 0;
    padding: 13px 16px;
    color: #c2f9dc;
    background-color: #234338;
    border-radius: 9px;
}

.error {
    margin: 14px 0;
    padding: 13px 16px;
    color: #ffdddd;
    background-color: #57252c;
    border-radius: 9px;
}
label {
    display: block;
    margin: 15px 0 7px;
    font-weight: 600;
}

input {
    width: 100%;
    padding: 10px;
    color: var(--text);
    background-color: var(--bg);
    border: 1px solid var(--line);
    border-radius: 6px;
    font: inherit;
}

input:focus {
    outline: 2px solid var(--link);
    outline-offset: 1px;
}
button,
.button {
    display: inline-block;
    margin-top: 19px;
    padding: 10px 18px;
    color: white;
    background-color: var(--accent);
    border: none;
    border-radius: 6px;
    font: inherit;
    font-weight: bold;
    cursor: pointer;
}

button:hover,
.button:hover {
    filter: brightness(1.13);
    text-decoration: none;
}

.secondary {
    color: white;
    background-color: #35405a;
}

.danger-btn {
    color: white;
    background-color: var(--danger);
}.row{display:flex;gap:12px;flex-wrap:wrap;align-items:center}.hint{font-size:.88rem;color:var(--muted)}.split{border-top:1px solid var(--line);margin-top:26px;padding-top:25px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0}.stat{border:1px solid var(--line);padding:16px;border-radius:10px}.stat b{display:block;overflow-wrap:anywhere}
.history{display:grid;gap:15px;margin-top:22px}.submission{border:1px solid var(--line);border-radius:12px;padding:18px}.submission h3{margin:0 0 6px}.submission p{margin:7px 0}.muted{color:var(--muted)}
@media(max-width:500px){.panel{padding:20px}main{margin-top:25px}}
</style></head><body>
<header>
    <h1>GameTrend</h1>

    <nav>
        <a href="/">Home</a>
        <a href="{{ url_for('survey_page') }}">Submit</a>
        <a href="/results">Results</a>

        {% if user %}
            <a href="{{ url_for('account_pages.dashboard') }}">
                My account
            </a>

            <a href="{{ url_for('account_pages.history') }}">
                My votes
            </a>
        {% else %}
            <a href="{{ url_for('account_pages.login') }}">
                Log in
            </a>

            <a href="{{ url_for('account_pages.register') }}">
                Sign up
            </a>
        {% endif %}
    </nav>
</header><main><div class="panel">
{% if error %}<div class="error" role="alert">{{ error }}</div>{% endif %}
{% if notice %}<div class="notice" role="status">{{ notice }}</div>{% endif %}
"""
BASE_END = "</div></main></body></html>"

LOGIN = r"""
<h1>Log in</h1><p class="sub">See your own survey history and manage your GameTrend profile.</p>
<form method="post" action="{{ url_for('account_pages.login') }}">
<input type="hidden" name="csrf_token" value="{{ csrf_token }}">
<input type="hidden" name="next" value="{{ next_path }}">
<label for="login">Username or email</label><input id="login" name="login" required maxlength="254" autocomplete="username" value="{{ login_value }}">
<label for="password">Password</label><input id="password" name="password" type="password" required autocomplete="current-password">
<button type="submit">Log in</button></form>
<p class="hint">No account? <a href="{{ url_for('account_pages.register') }}">Create one</a>.</p>
"""

REGISTER = r"""
<h1>Create an account</h1><p class="sub">Track your own gaming choices while contributing to the community rankings.</p>
<form method="post" action="{{ url_for('account_pages.register') }}">
<input type="hidden" name="csrf_token" value="{{ csrf_token }}">
<label for="username">Username</label><input id="username" name="username" required minlength="3" maxlength="20" pattern="[A-Za-z0-9_]+" autocomplete="username" value="{{ username_value }}">
<label for="email">Email</label><input id="email" name="email" type="email" required maxlength="254" autocomplete="email" value="{{ email_value }}">
<label for="password">Password</label><input id="password" name="password" type="password" required minlength="12" maxlength="128" autocomplete="new-password">
<p class="hint">Use at least 12 characters. Do not reuse another account's password.</p>
<label for="confirm">Confirm password</label><input id="confirm" name="confirm" type="password" required minlength="12" autocomplete="new-password">
<button type="submit">Sign up</button></form>
<p class="hint">Already registered? <a href="{{ url_for('account_pages.login') }}">Log in</a>.</p>
"""

DASHBOARD = r"""
<h1>Your GameTrend account</h1><p class="sub">Welcome back, {{ user.username }}.</p>
<div class="stats"><div class="stat"><span class="muted">Username</span><b>{{ user.username }}</b></div>
<div class="stat"><span class="muted">Email</span><b>{{ user.email }}</b></div></div>
<div class="row"><a class="button" href="{{ url_for('account_pages.history') }}">View my votes</a>
<a
    class="button secondary"
    href="{{ url_for('survey_page') }}"
>
    Submit a survey
</a></div>
<div class="split"><h2>Edit profile</h2><p class="hint">Enter your current password to change your account details.</p>
<form method="post" action="{{ url_for('account_pages.profile') }}">
<input type="hidden" name="csrf_token" value="{{ csrf_token }}">
<label for="username">Username</label><input id="username" name="username" required maxlength="20" value="{{ user.username }}">
<label for="email">Email</label><input id="email" name="email" type="email" required maxlength="254" value="{{ user.email }}">
<label for="current_password">Current password</label><input id="current_password" name="current_password" type="password" required autocomplete="current-password">
<button type="submit">Save profile</button></form></div>
<div class="split"><h2>Change password</h2>
<form method="post" action="{{ url_for('account_pages.password') }}">
<input type="hidden" name="csrf_token" value="{{ csrf_token }}">
<label for="old_password">Current password</label><input id="old_password" name="current_password" type="password" required autocomplete="current-password">
<label for="new_password">New password</label><input id="new_password" name="new_password" type="password" required minlength="12" maxlength="128" autocomplete="new-password">
<label for="confirm_password">Confirm new password</label><input id="confirm_password" name="confirm" type="password" required autocomplete="new-password">
<button type="submit">Update password</button></form></div>
<div class="split"><h2>Sign out</h2>
<form method="post" action="{{ url_for('account_pages.logout') }}">
<input type="hidden" name="csrf_token" value="{{ csrf_token }}"><button class="secondary" type="submit">Log out</button>
</form></div>
<div class="split"><h2>Delete account</h2><p class="hint">Deleting your account removes its profile and personal submission history links. Your past votes remain anonymously in the public totals.</p>
<form method="post" action="{{ url_for('account_pages.delete') }}">
<input type="hidden" name="csrf_token" value="{{ csrf_token }}">
<label for="delete_password">Current password</label><input id="delete_password" name="current_password" type="password" required autocomplete="current-password">
<label for="confirm_delete">Type DELETE to confirm</label><input id="confirm_delete" name="confirmation" required autocomplete="off">
<button type="submit" class="danger-btn">Permanently delete account</button></form></div>
"""

HISTORY = r"""
<h1>My survey history</h1><p class="sub">Your latest 100 surveys. </p>
{% if submissions %}<div class="history">
{% for s in submissions %}<article class="submission">
<h3>{{ s.platform }} <span class="muted">#{{ s.submission_id }}</span></h3>
<p class="hint">{{ s.created_at }}</p>
<p><strong>Favorite:</strong> {{ s.favorite or '—' }}</p>
<p><strong>Most played:</strong> {{ s.most_played or '—' }}</p>
<p><strong>Currently playing:</strong> {{ s.currently_playing or '—' }}</p>
</article>{% endfor %}</div>
{% else %}<p>No saved surveys yet. <a href="{{ url_for('survey_page') }}">
    Submit your first survey
</a> while signed in.</p>{% endif %}
"""


def render_page(title: str, contents: str, **context):
    return render_template_string(BASE_START + contents + BASE_END, title=title, **context)
