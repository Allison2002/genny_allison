#!/usr/bin/env python3
"""Safely update the current local portfolio without replacing unrelated edits.
Run from repository root: python apply_updates.py
"""
from pathlib import Path
from datetime import datetime
import re, shutil, sys

root = Path.cwd()
if not (root/'index.html').exists() or not (root/'pages').is_dir():
    sys.exit('Run from genny_allison root (folder containing index.html and pages/).')
css_src = Path(__file__).resolve().parent/'styles'/'portfolio-finish.css'
if not css_src.exists(): sys.exit('Missing package stylesheet.')
backup = root/'portfolio-backups'/('contact-project-'+datetime.now().strftime('%Y%m%d-%H%M%S'))
changes=[]
def save(path, new):
    original=path.read_text(encoding='utf-8')
    if original==new: return
    dest=backup/path.relative_to(root);dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(path,dest)
    path.write_text(new,encoding='utf-8')
    changes.append(str(path.relative_to(root)))

# Only change links that lead to the obsolete Contact destination.
old_target=re.compile(r'(?i)(?:https?://127\.0\.0\.1:5500)?/?pages/project3/project3-the-design\.html#author-bio')
for page in [root/'index.html',*sorted((root/'pages').rglob('*.html'))]:
    if not page.is_file():continue
    s=page.read_text(encoding='utf-8')
    s=old_target.sub('/pages/contact.html',s)
    # Fix old resume download links without touching unrelated project PDFs.
    if page.name=='contact.html':
        s=s.replace('/img/genny_allison_resume/gennyallison-resume.pdf','/pages/Genny_Allison_Final_Designed_Resume.pdf')
        s=re.sub(r'download="gennyallison-resume\.pdf"', 'download="Genny_Allison_Final_Designed_Resume.pdf"',s)
    save(page,s)

# Replace ONLY the legacy contact main, preserving current header/footer/navigation.
contact=root/'pages/contact.html'
if contact.exists():
    s=contact.read_text(encoding='utf-8')
    if 'id="contactme-form"' in s:
        main='''<main class="portfolio-contact" id="contactme-form">
  <section class="contact-panel" aria-labelledby="contact-title">
    <p class="contact-eyebrow">LET'S CONNECT</p>
    <h1 id="contact-title">Have something in mind?</h1>
    <p class="contact-intro">Whether it's a technical challenge, an interesting project, or a conversation about my work, I'd be glad to hear from you.</p>
    <div class="contact-columns">
      <div class="contact-details">
        <h2>Get in touch</h2>
        <p>Email is usually the best way to reach me. You can also find my work and professional background below.</p>
        <dl>
          <dt>Email</dt><dd><a href="mailto:gallison.eliteservices@gmail.com">gallison.eliteservices@gmail.com</a></dd>
          <dt>LinkedIn</dt><dd><a href="https://www.linkedin.com/in/genny-allison/">Connect on LinkedIn</a></dd>
          <dt>Portfolio</dt><dd><a href="/pages/collections.html">Browse selected work</a></dd>
          <dt>Résumé</dt><dd><a href="/pages/Genny_Allison_Final_Designed_Resume.pdf" target="_blank" rel="noopener">View my résumé (PDF)</a></dd>
        </dl>
      </div>
      <div class="contact-form-shell">
        <h2>Send a message</h2>
        <form class="contact-form-updated" action="https://formspree.io/f/xgveazlv" method="POST">
          <label for="contact-name">Name</label><input id="contact-name" name="name" autocomplete="name" required>
          <label for="contact-email">Email</label><input id="contact-email" name="email" type="email" autocomplete="email" required>
          <label for="contact-message">Message</label><textarea id="contact-message" name="message" rows="6" required></textarea>
          <input type="hidden" name="_subject" value="Portfolio contact message">
          <button type="submit">Send message</button>
        </form>
        <p class="contact-small">Please don't send private account credentials or confidential information through this form.</p>
      </div>
    </div>
  </section>
</main>'''
        pattern=r'<main\b[^>]*\bid=["\']contactme-form["\'][^>]*>[\s\S]*?</main>'
        s,count=re.subn(pattern,main,s,count=1,flags=re.I)
        if count!=1:sys.exit('Contact markup did not match. No rewrite applied; investigate manually.')
        save(contact,s)
    else: print('Contact main no longer matches legacy version; preserved current HTML.')

# Attach dedicated CSS to updated Contact and older project pages; no content destruction.
for page in ([contact] if contact.exists() else [])+sorted((root/'pages').glob('project*/*.html')):
    s=page.read_text(encoding='utf-8')
    if 'portfolio-finish.css' not in s and '</head>' in s:
        s=s.replace('</head>','  <link rel="stylesheet" href="/styles/portfolio-finish.css">\n</head>',1)
    if page.parent.name.startswith('project'):
        s=re.sub(r'<body(\s[^>]*)?>',lambda m:'<body'+(m.group(1) or '')+' class="portfolio-project-page">' if 'class=' not in (m.group(1) or '') else m.group(0).replace('class="','class="portfolio-project-page ',1),s,count=1,flags=re.I)
    save(page,s)

css_dest=root/'styles/portfolio-finish.css';css_dest.parent.mkdir(parents=True,exist_ok=True)
if css_dest.exists():
    previous=css_dest.read_text(encoding='utf-8')
    if previous!=css_src.read_text(encoding='utf-8'):
        dest=backup/'styles/portfolio-finish.css';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(css_dest,dest)
shutil.copy2(css_src,css_dest)
if str(css_dest.relative_to(root)) not in changes:changes.append('styles/portfolio-finish.css')
print('Updated',len(changes),'files. Backups:',backup if backup.exists() else '(no content changes)')
for p in changes:print('  ',p)
print('IMPORTANT: Confirm Formspree form ID in your account and send a test message before publishing.')
