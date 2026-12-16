from prompt_toolkit.formatted_text.html import HTML
from prompt_toolkit.history import FileHistory
from prompt_toolkit.shortcuts import PromptSession

from minisweagent import global_config_dir
from minisweagent.utils.text import clean_surrogates


class _LazyPromptSession:
    """Build the PromptSession on first use.

    prompt_toolkit constructs Win32Output at PromptSession() time, which raises
    NoConsoleScreenBufferError when no Windows console buffer exists (pipes,
    service hosts, non-interactive CI). Building it lazily keeps ``import
    minisweagent`` and every non-interactive path working, and only fails if a
    prompt is actually requested without a console.
    """

    def __init__(self, **kwargs):
        self._kwargs = kwargs
        self._session = None

    def _get(self) -> PromptSession:
        if self._session is None:
            self._session = PromptSession(**self._kwargs)
        return self._session

    def prompt(self, *args, **kwargs):
        r = self._get().prompt(*args, **kwargs)
        return clean_surrogates(r) if isinstance(r, str) else r

    def __getattr__(self, name):
        return getattr(self._get(), name)


_history = FileHistory(global_config_dir / "interactive_history.txt")
prompt_session = _LazyPromptSession(history=_history)
_multiline_prompt_session = _LazyPromptSession(history=_history, multiline=True)


def _multiline_prompt() -> str:
    return _multiline_prompt_session.prompt(
        "",
        bottom_toolbar=HTML(
            "Submit message: <b fg='yellow' bg='black'>Esc, then Enter</b> | "
            "Navigate history: <b fg='yellow' bg='black'>Arrow Up/Down</b> | "
            "Search history: <b fg='yellow' bg='black'>Ctrl+R</b>"
        ),
    )
