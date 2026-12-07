"""Localize source files before Material generates virtual blog pages."""
from mkdocs.plugins import event_priority


@event_priority(-200)
def on_config(config):
    # static-i18n 1.3.1 runs on_files at -100, after Material blog (-50).
    # It then drops virtual archive/pagination files and loses Post objects.
    # Move only this event before the blog; keep its on_nav localization last.
    events = config.plugins.events['files']
    i18n = config.plugins['i18n']
    blog = config.plugins['material/blog']
    localize = next(event for event in events if getattr(event, '__self__', None) is i18n)
    generate = next(event for event in events if getattr(event, '__self__', None) is blog)
    if events.index(localize) > events.index(generate):
        events.remove(localize)
        events.insert(events.index(generate), localize)
    return config
