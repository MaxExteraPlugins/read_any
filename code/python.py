__id__ = "read_any"
__name__ = "Read Any"
__description__ = "Позволяет прочитать выбранные чаты одной кнопкой или автоматически. Добавляйте чаты через меню трех точек в чате (⋮ → Плагины). Управляйте через настройки плагина."
__author__ = "@itNotMax - @MaxExteraPlugins"
__version__ = "1.8.6"
__min_version__ = "12.10.6"
__app_version__ = ">=12.5.1"
__sdk_version__ = ">=1.4.3.3"
__icon__ = "MaxExteraPluginsStickers/13"

from base_plugin import BasePlugin, MenuItemData, MenuItemType
from client_utils import (
    get_messages_controller,
    get_messages_storage,
    get_notification_center,
    get_last_fragment,
)
from android_utils import run_on_ui_thread, OnClickListener
from ui.bulletin import BulletinHelper
from ui.settings import Header, Text, Divider, Switch, Selector
from hook_utils import find_class, get_private_field
from java import jclass, dynamic_proxy
from typing import Dict, Any, List
import json

BUTTON_ID = 229


def _is_home_dialogs(fragment):
    try:
        if fragment is None:
            return False
        class_name = fragment.getClass().getName()
        if class_name != "org.telegram.ui.DialogsActivity":
            return False
        try:
            folder_id = get_private_field(fragment, "folderId")
            if folder_id is not None and int(folder_id) != 0:
                return False
        except Exception:
            pass
        try:
            only_select = get_private_field(fragment, "onlySelect")
            if bool(only_select):
                return False
        except Exception:
            pass
        return True
    except Exception:
        return False


def _has_sliding_fragment(fragment):
    try:
        container = fragment.rightSlidingDialogContainer
        if container is not None:
            try:
                if container.hasFragment():
                    return True
            except Exception:
                cf = get_private_field(container, "currentFragment")
                if cf is not None:
                    return True
    except Exception:
        pass
    return False


def _find_home_fragment():
    try:
        LaunchActivity = jclass("org.telegram.ui.LaunchActivity")
        if hasattr(LaunchActivity, "getLastFragmentIncludeMainTabs"):
            f = LaunchActivity.getLastFragmentIncludeMainTabs()
            if f is not None and _is_home_dialogs(f):
                return f
    except Exception:
        pass
    try:
        f = get_last_fragment()
        if f is not None and _is_home_dialogs(f):
            return f
    except Exception:
        pass
    try:
        f = get_last_fragment()
        if f is not None:
            layout = f.getParentLayout()
            if layout is not None:
                stack = layout.getFragmentStack()
                if stack is not None:
                    for i in range(stack.size()):
                        sf = stack.get(i)
                        if _is_home_dialogs(sf):
                            return sf
    except Exception:
        pass
    try:
        LaunchActivity = jclass("org.telegram.ui.LaunchActivity")
        f = LaunchActivity.getLastFragment()
        if f is not None and _is_home_dialogs(f):
            return f
    except Exception:
        pass
    try:
        LaunchActivity = jclass("org.telegram.ui.LaunchActivity")
        activity = LaunchActivity.instance
        if activity is not None:
            stack = activity.mainFragmentsStack
            if stack is not None:
                for i in range(stack.size()):
                    f = stack.get(i)
                    if _is_home_dialogs(f):
                        return f
    except Exception:
        pass
    try:
        LaunchActivity = jclass("org.telegram.ui.LaunchActivity")
        activity = LaunchActivity.instance
        if activity is not None:
            layout = activity.getActionBarLayout()
            if layout is not None:
                stack = layout.getFragmentStack()
                if stack is not None:
                    for i in range(stack.size()):
                        f = stack.get(i)
                        if _is_home_dialogs(f):
                            return f
    except Exception:
        pass
    return None


class DialogsCreateViewHook:
    def __init__(self, plugin):
        self.plugin = plugin

    def after_hooked_method(self, param):
        try:
            fragment = param.thisObject
            if not _is_home_dialogs(fragment):
                return
            self.plugin._sliding_open = False
            self.plugin._injected_btn = None
            run_on_ui_thread(lambda: self.plugin._inject_button(fragment), 300)
        except Exception:
            pass


class DialogsResumeHook:
    def __init__(self, plugin):
        self.plugin = plugin

    def after_hooked_method(self, param):
        try:
            fragment = param.thisObject
            if not _is_home_dialogs(fragment):
                return
            if _has_sliding_fragment(fragment):
                return
            run_on_ui_thread(lambda: self.plugin._inject_button(fragment), 100)
        except Exception:
            pass


class DialogsFullyVisibleHook:
    def __init__(self, plugin):
        self.plugin = plugin

    def after_hooked_method(self, param):
        try:
            fragment = param.thisObject
            if not _is_home_dialogs(fragment):
                return
            if _has_sliding_fragment(fragment):
                return
            run_on_ui_thread(lambda: self.plugin._inject_button(fragment), 200)
        except Exception:
            pass


class SlidingPresentHook:
    def __init__(self, plugin):
        self.plugin = plugin

    def after_hooked_method(self, param):
        try:
            self.plugin._on_sliding_opened()
        except Exception:
            pass


class SlidingFinishPreviewHook:
    def __init__(self, plugin):
        self.plugin = plugin

    def after_hooked_method(self, param):
        try:
            self.plugin._on_sliding_closed()
        except Exception:
            pass



# ============================================================
# MaxExteraPlugins Shared Author & Channel Subscription Module
# ============================================================
class AuthorChannelHelper:
    CONFIG_URL = "https://raw.githubusercontent.com/MaxExteraPlugins/config/main/links.json"
    GLOBAL_PREFS_NAME = "max_extera_plugins_global"
    HINT_TAG = "mep_sub_hint_cell"

    DEFAULT_LINKS = {
        "channel_username": "MaxExteraPlugins",
        "channel_url": "https://t.me/MaxExteraPlugins",
        "header": {"ru": "MaxExteraPlugins", "en": "MaxExteraPlugins"},
        "buttons": [
            {"title": {"ru": "Канал автора", "en": "Author's Channel"}, "icon": "msg_channel", "url": "https://t.me/MaxExteraPlugins"},
            {"title": {"ru": "Сообщить о баге", "en": "Report a bug"}, "icon": "msg_help", "url": "https://t.me/MaxExteraBot"}
        ]
    }

    _TEXTS = {
        "hint_title": {"ru": "MaxExteraPlugins", "en": "MaxExteraPlugins"},
        "hint_subtitle": {
            "ru": "Вы используете наши плагины — будем рады подписке!",
            "en": "You use our plugins — we'd appreciate your subscription!"
        },
        "settings_channel": {"ru": "Канал автора", "en": "Author's Channel"},
        "settings_bug_report": {"ru": "Сообщить о баге", "en": "Report a bug"}
    }

    @classmethod
    def is_ru(cls) -> bool:
        try:
            from org.telegram.messenger import LocaleController
            lang = str(LocaleController.getInstance().getCurrentLocale().getLanguage() or "").lower()
            return lang in ("ru", "be", "uk", "kk")
        except Exception:
            return True

    @classmethod
    def tr(cls, key: str) -> str:
        entry = cls._TEXTS.get(key, {})
        return entry.get("ru" if cls.is_ru() else "en", entry.get("en", key))

    def __init__(self, plugin, icon_sticker=None):
        self.plugin = plugin
        self.icon_sticker = icon_sticker or getattr(plugin, "__icon__", "MaxExteraPluginsStickers/1")
        self._stopped = False
        self._not_sub_verified = False
        self._recheck_on_resume = False
        self._dialogs_hooks = []

    def _get_global_prefs(self):
        try:
            from org.telegram.messenger import ApplicationLoader
            ctx = ApplicationLoader.applicationContext
            if ctx is not None:
                return ctx.getSharedPreferences(self.GLOBAL_PREFS_NAME, 0)
        except Exception:
            pass
        return None

    def _get_g_bool(self, key: str, default: bool = False) -> bool:
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                return bool(prefs.getBoolean(key, default))
        except Exception:
            pass
        return default

    def _set_g_bool(self, key: str, val: bool):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                prefs.edit().putBoolean(key, bool(val)).apply()
        except Exception:
            pass

    def _get_g_long(self, key: str, default: int = 0) -> int:
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                return int(prefs.getLong(key, int(default)))
        except Exception:
            pass
        return int(default)

    def _set_g_long(self, key: str, val: int):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                prefs.edit().putLong(key, int(val)).apply()
        except Exception:
            pass

    def _get_g_str(self, key: str, default=None):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                return prefs.getString(key, default)
        except Exception:
            pass
        return default

    def _set_g_str(self, key: str, val: str):
        try:
            prefs = self._get_global_prefs()
            if prefs is not None:
                prefs.edit().putString(key, str(val)).apply()
        except Exception:
            pass

    def _is_globally_dismissed(self) -> bool:
        if self._get_g_bool("sub_card_dismissed", False):
            return True
        try:
            if bool(self.plugin.get_setting("never_show_sub_prompt", False)):
                self._set_g_bool("sub_card_dismissed", True)
                return True
        except Exception:
            pass
        return False

    def _is_globally_subscribed(self) -> bool:
        if self._get_g_bool("sub_was_subscribed", False):
            return True
        try:
            if bool(self.plugin.get_setting("was_subscribed", False)):
                self._set_g_bool("sub_was_subscribed", True)
                return True
        except Exception:
            pass
        return False

    def on_load(self):
        self._stopped = False
        self._not_sub_verified = False
        self._recheck_on_resume = False
        self._load_remote_links_async()
        if not self._is_globally_dismissed() and not self._is_globally_subscribed():
            self._install_dialogs_hooks()
            self._check_initial_subscription_flow()

    def on_event(self, event_type):
        try:
            if self._stopped or not self._recheck_on_resume:
                return
            if self._is_globally_dismissed() or self._is_globally_subscribed():
                self._recheck_on_resume = False
                self._hide_hint_now()
                return
            name = str(event_type).upper()
            if name.endswith("START") or name.endswith("RESUME"):
                self._recheck_on_resume = False
                def _bg_check():
                    try:
                        if self._stopped:
                            return
                        if self.is_subscribed():
                            self._set_g_bool("sub_was_subscribed", True)
                            try:
                                self.plugin.set_setting("was_subscribed", True)
                            except Exception:
                                pass
                            self._not_sub_verified = False
                            self._hide_hint_now()
                    except Exception:
                        pass
                from client_utils import run_on_queue, EXTERNAL_NETWORK_QUEUE
                run_on_queue(_bg_check, EXTERNAL_NETWORK_QUEUE)
        except Exception:
            pass

    def on_unload(self):
        self._stopped = True
        self._unhook_dialogs()

    def is_allowed(self) -> bool:
        return True

    def _get_links(self) -> dict:
        import json
        raw = self._get_g_str("remote_links_cache", None)
        if not raw:
            raw = self.plugin.get_setting("remote_links_cache", None)
        if raw:
            try:
                data = json.loads(str(raw))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return self.DEFAULT_LINKS

    def _load_remote_links_async(self):
        def worker():
            try:
                if self._stopped:
                    return
                import time, urllib.request, json
                now = int(time.time())
                last_ts = self._get_g_long("remote_links_cache_ts", 0)
                if not last_ts:
                    last_ts = int(self.plugin.get_setting("remote_links_cache_ts", 0) or 0)
                cached = self._get_g_str("remote_links_cache", None) or self.plugin.get_setting("remote_links_cache", None)
                if now - last_ts < 21600 and cached:
                    cid = self._get_g_long("resolved_channel_id", 0) or int(self.plugin.get_setting("resolved_channel_id", 0) or 0)
                    if not cid:
                        links = self._get_links()
                        self._resolve_channel_in_telegram(links.get("channel_username", "MaxExteraPlugins"))
                    return
                req = urllib.request.Request(self.CONFIG_URL, headers={"User-Agent": "MaxExteraPlugins"})
                with urllib.request.urlopen(req, timeout=4) as resp:
                    if resp.status == 200 and not self._stopped:
                        data = json.loads(resp.read().decode("utf-8"))
                        if isinstance(data, dict):
                            raw_str = json.dumps(data)
                            self._set_g_str("remote_links_cache", raw_str)
                            self._set_g_long("remote_links_cache_ts", now)
                            try:
                                self.plugin.set_setting("remote_links_cache", raw_str)
                                self.plugin.set_setting("remote_links_cache_ts", now)
                            except Exception:
                                pass
                            self._resolve_channel_in_telegram(data.get("channel_username", "MaxExteraPlugins"))
            except Exception:
                pass
        from client_utils import run_on_queue, EXTERNAL_NETWORK_QUEUE
        run_on_queue(worker, EXTERNAL_NETWORK_QUEUE)

    def _open_url(self, url: str, view=None):
        try:
            from org.telegram.messenger.browser import Browser
            from org.telegram.messenger import ApplicationLoader
            from client_utils import get_last_fragment
            ctx = None
            if view is not None:
                ctx = view.getContext()
            if ctx is None:
                frag = get_last_fragment()
                if frag is not None:
                    ctx = frag.getParentActivity()
            if ctx is None:
                ctx = ApplicationLoader.applicationContext
            Browser.openUrl(ctx, url)
        except Exception:
            pass

    def _resolve_channel_in_telegram(self, username: str):
        try:
            from org.telegram.messenger import UserConfig, MessagesController
            from org.telegram.tgnet import TLRPC, ConnectionsManager
            from client_utils import RequestCallback
            clean_user = str(username or "").lstrip("@")
            if not clean_user:
                return
            acc = int(UserConfig.selectedAccount)
            mc = MessagesController.getInstance(acc)
            if not mc:
                return
            req = TLRPC.TL_contacts_resolveUsername()
            req.username = clean_user
            helper_ref = self
            def _on_resolved(response, error):
                try:
                    if helper_ref._stopped or error is not None or response is None:
                        return
                    chats = getattr(response, "chats", None)
                    if chats is not None and chats.size() > 0:
                        try:
                            MessagesController.getInstance(acc).putChats(chats, False)
                        except Exception:
                            pass
                        c = chats.get(0)
                        cid = int(getattr(c, "id", 0) or 0)
                        if cid > 0:
                            helper_ref._set_g_long("resolved_channel_id", cid)
                            try:
                                helper_ref.plugin.set_setting("resolved_channel_id", cid)
                            except Exception:
                                pass
                except Exception:
                    pass
            ConnectionsManager.getInstance(acc).sendRequest(req, RequestCallback(_on_resolved, acc))
        except Exception:
            pass

    def is_subscribed(self) -> bool:
        try:
            from org.telegram.messenger import UserConfig, MessagesController, MessagesStorage
            from java.lang import Long as JLong
            links = self._get_links()
            target = str(links.get("channel_username", "MaxExteraPlugins") or "MaxExteraPlugins").lower().lstrip("@")
            saved_cid = self._get_g_long("resolved_channel_id", 0) or int(self.plugin.get_setting("resolved_channel_id", 0) or 0)

            for acc in range(UserConfig.MAX_ACCOUNT_COUNT):
                try:
                    uconf = UserConfig.getInstance(acc)
                    if not uconf.isClientActivated():
                        continue

                    mc = MessagesController.getInstance(acc)
                    storage = MessagesStorage.getInstance(acc)

                    # 1. In-memory check by resolved_channel_id
                    if saved_cid and mc is not None:
                        try:
                            c = mc.getChat(JLong(saved_cid))
                            if c is not None:
                                left = bool(getattr(c, "left", True))
                                kicked = bool(getattr(c, "kicked", False))
                                if not left and not kicked:
                                    return True
                        except Exception:
                            pass

                    # 2. In-memory check by username
                    if mc is not None:
                        try:
                            chat = mc.getUserOrChat(target)
                            if chat is not None:
                                cid = int(getattr(chat, "id", 0) or 0)
                                if cid and not saved_cid:
                                    saved_cid = cid
                                    self._set_g_long("resolved_channel_id", cid)
                                    try:
                                        self.plugin.set_setting("resolved_channel_id", cid)
                                    except Exception:
                                        pass
                                left = bool(getattr(chat, "left", True))
                                kicked = bool(getattr(chat, "kicked", False))
                                if not left and not kicked:
                                    return True
                        except Exception:
                            pass

                    # 3. In-memory dialogs check
                    if mc is not None:
                        try:
                            dialog_lists = []
                            d_chan = getattr(mc, "dialogsChannelsOnly", None)
                            if d_chan is not None and d_chan.size() > 0:
                                dialog_lists.append(d_chan)
                            d_all = mc.getAllDialogs() if hasattr(mc, "getAllDialogs") else getattr(mc, "allDialogs", None)
                            if d_all is not None and d_all.size() > 0:
                                dialog_lists.append(d_all)

                            for d_list in dialog_lists:
                                limit = min(d_list.size(), 300)
                                for i in range(limit):
                                    d = d_list.get(i)
                                    did = getattr(d, "id", 0)
                                    if did < 0:
                                        cid = -did
                                        if saved_cid and cid == saved_cid:
                                            c = mc.getChat(JLong(cid))
                                            if c is not None:
                                                left = bool(getattr(c, "left", True))
                                                kicked = bool(getattr(c, "kicked", False))
                                                if not left and not kicked:
                                                    return True
                                        else:
                                            c = mc.getChat(JLong(cid))
                                            if c is not None:
                                                uname = str(getattr(c, "username", "") or "").lower()
                                                if uname == target:
                                                    if not saved_cid:
                                                        saved_cid = cid
                                                        self._set_g_long("resolved_channel_id", cid)
                                                        try:
                                                            self.plugin.set_setting("resolved_channel_id", cid)
                                                        except Exception:
                                                            pass
                                                    left = bool(getattr(c, "left", True))
                                                    kicked = bool(getattr(c, "kicked", False))
                                                    if not left and not kicked:
                                                        return True
                        except Exception:
                            pass

                    # 4. Storage check (SQLite on disk)
                    if storage is not None and saved_cid:
                        try:
                            if storage.containsLocalDialog(JLong(-saved_cid)):
                                c_sync = storage.getChatSync(JLong(saved_cid))
                                if c_sync is not None:
                                    left = bool(getattr(c_sync, "left", True))
                                    kicked = bool(getattr(c_sync, "kicked", False))
                                    if not left and not kicked:
                                        return True
                                else:
                                    return True
                        except Exception:
                            pass

                        try:
                            db = storage.getDatabase()
                            if db is not None:
                                cur = db.queryFinalized("SELECT did FROM dialogs WHERE did = ?", [JLong(-saved_cid)])
                                if cur is not None:
                                    has_row = bool(cur.next())
                                    cur.dispose()
                                    if has_row:
                                        return True
                        except Exception:
                            pass
                except Exception:
                    pass
        except Exception:
            pass
        return False

    def _build_author_items(self):
        from ui.settings import Header, Text
        links = self._get_links()
        buttons_config = links.get("buttons")

        author_items = []
        if isinstance(buttons_config, list):
            for btn in buttons_config:
                if not isinstance(btn, dict):
                    continue
                raw_url = btn.get("url")
                if isinstance(raw_url, dict):
                    keys = [
                        getattr(self.plugin, "id", None),
                        globals().get("__id__", None),
                        globals().get("__name__", None),
                        self.plugin.__class__.__name__
                    ]
                    keys += [k.lower() for k in keys if isinstance(k, str)]
                    resolved_url = ""
                    for k in keys:
                        if k and k in raw_url:
                            resolved_url = str(raw_url[k] or "").strip()
                            if resolved_url:
                                break
                    url = resolved_url
                elif isinstance(raw_url, str):
                    url = raw_url.strip()
                else:
                    url = ""

                if not url:
                    continue

                title_data = btn.get("title")
                if isinstance(title_data, dict):
                    title = title_data.get("ru" if self.is_ru() else "en") or title_data.get("en") or title_data.get("ru") or ""
                elif isinstance(title_data, str) and title_data:
                    title = title_data
                else:
                    title = btn.get("title_ru" if self.is_ru() else "title_en") or btn.get("title_ru") or btn.get("title_en") or ""

                if not title:
                    continue
                icon = str(btn.get("icon") or "msg_channel").strip()

                def make_click(u):
                    return lambda v=None: self._open_url(u, v)

                author_items.append(Text(text=title, icon=icon, on_click=make_click(url)))
        else:
            for k, text_key, icon_name in [
                ("channel_url", "settings_channel", "msg_channel"),
                ("bug_report_url", "settings_bug_report", "msg_help")
            ]:
                u = str(links.get(k) or "").strip()
                if u:
                    author_items.append(Text(text=self.tr(text_key), icon=icon_name, on_click=lambda v=None, target_u=u: self._open_url(target_u, v)))

        hdr = links.get("header") or "MaxExteraPlugins"
        if isinstance(hdr, dict):
            hdr_text = hdr.get("ru" if self.is_ru() else "en") or hdr.get("ru") or hdr.get("en") or "MaxExteraPlugins"
        else:
            hdr_text = str(hdr)
        return hdr_text, author_items

    def append_settings(self, original_items=None) -> list:
        from ui.settings import Header, Divider

        if original_items and any(getattr(x, "text", "") == "MaxExteraPlugins" for x in original_items if type(x).__name__ == "Header"):
            return original_items

        hdr_text, author_items = self._build_author_items()
        res = list(original_items) if original_items else []
        if author_items:
            if res and type(res[-1]).__name__ != "Divider":
                res.append(Divider())
            res.append(Header(text=hdr_text))
            res.extend(author_items)
        return res

    def prepend_settings(self, original_items=None) -> list:
        return self.append_settings(original_items)

    def _is_main_dialogs_screen(self, fragment) -> bool:
        try:
            if fragment is None:
                return False
            if str(fragment.getClass().getName()) != "org.telegram.ui.DialogsActivity":
                return False
            from hook_utils import get_private_field
            try:
                fid = get_private_field(fragment, "folderId")
                if fid is not None and int(fid) != 0:
                    return False
            except Exception:
                pass
            try:
                only_sel = get_private_field(fragment, "onlySelect")
                if bool(only_sel):
                    return False
            except Exception:
                pass
            return True
        except Exception:
            return False

    def _get_current_dialogs_fragment(self):
        try:
            from java import jclass
            LaunchActivity = jclass("org.telegram.ui.LaunchActivity")
            if hasattr(LaunchActivity, "getLastFragmentIncludeMainTabs"):
                f = LaunchActivity.getLastFragmentIncludeMainTabs()
                if f is not None and self._is_main_dialogs_screen(f):
                    return f
        except Exception:
            pass
        try:
            from client_utils import get_last_fragment
            f = get_last_fragment()
            if f is not None and self._is_main_dialogs_screen(f):
                return f
        except Exception:
            pass
        return None

    def _install_dialogs_hooks(self):
        if self._dialogs_hooks:
            return
        try:
            from hook_utils import find_class
            from base_plugin import MethodHook
            hook_all = getattr(self.plugin, "hook_all_methods", None)
            if hook_all is None:
                return
            dialogs_clazz = find_class("org.telegram.ui.DialogsActivity")
            if dialogs_clazz is None:
                return
            helper_ref = self

            class _MepDialogsHook(MethodHook):
                def after_hooked_method(self, param):
                    try:
                        if helper_ref._stopped or not helper_ref._not_sub_verified:
                            return
                        if helper_ref._is_globally_dismissed() or helper_ref._is_globally_subscribed():
                            helper_ref._hide_hint_on_fragment(param.thisObject)
                            return
                        helper_ref._show_hint_on_fragment(param.thisObject)
                    except Exception:
                        pass

            h_cls = _MepDialogsHook()
            for mname in ("onResume", "onBecomeFullyVisible"):
                try:
                    uh = hook_all(dialogs_clazz, mname, h_cls)
                    if uh is not None:
                        if isinstance(uh, (list, tuple, set)):
                            self._dialogs_hooks.extend([h for h in uh if h is not None])
                        else:
                            self._dialogs_hooks.append(uh)
                except Exception:
                    pass
        except Exception:
            pass

    def _unhook_dialogs(self):
        unhook = getattr(self.plugin, "unhook_method", None)
        if unhook is not None:
            for h in self._dialogs_hooks:
                try:
                    unhook(h)
                except Exception:
                    pass
        self._dialogs_hooks = []

    def _dismiss_hint_forever(self, top_panel, cell):
        self._set_g_bool("sub_card_dismissed", True)
        self._not_sub_verified = False
        self._recheck_on_resume = False
        self._unhook_dialogs()
        try:
            from android.view import View
            if top_panel is not None and cell is not None:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, False)
                else:
                    cell.setVisibility(View.GONE)
        except Exception:
            pass

    def _hide_hint_on_fragment(self, fragment):
        try:
            if fragment is None:
                return
            from hook_utils import get_private_field
            from android.view import View
            top_panel = get_private_field(fragment, "topPanelLayout")
            if top_panel is None:
                return
            cell = top_panel.findViewWithTag(self.HINT_TAG)
            if cell is not None:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, False)
                else:
                    cell.setVisibility(View.GONE)
        except Exception:
            pass

    def _hide_hint_now(self):
        def _ui():
            try:
                self._hide_hint_on_fragment(self._get_current_dialogs_fragment())
            except Exception:
                pass
        try:
            from android_utils import run_on_ui_thread
            run_on_ui_thread(_ui)
        except Exception:
            pass

    def _show_hint_on_fragment(self, fragment):
        try:
            if self._stopped or not self._is_main_dialogs_screen(fragment):
                return
            if self._is_globally_dismissed() or self._is_globally_subscribed():
                self._hide_hint_on_fragment(fragment)
                return
            from hook_utils import get_private_field
            from android.view import View
            top_panel = get_private_field(fragment, "topPanelLayout")
            if top_panel is None:
                return

            cell = None
            try:
                cell = top_panel.findViewWithTag(self.HINT_TAG)
            except Exception:
                cell = None

            if cell is not None:
                try:
                    if cell.getVisibility() == View.VISIBLE:
                        return
                except Exception:
                    pass

            if cell is None:
                from hook_utils import find_class
                from android_utils import OnClickListener
                hint_cls = find_class("org.telegram.ui.Cells.DialogsHintCell")
                if hint_cls is None:
                    return
                ctx = top_panel.getContext()
                if ctx is None:
                    return
                cell = hint_cls(ctx)
                try:
                    cell.setTag(self.HINT_TAG)
                except Exception:
                    pass
                try:
                    from org.telegram.ui.ActionBar import Theme
                    cell.setBackground(Theme.getSelectorDrawable(False))
                except Exception:
                    pass
                top_panel.addView(cell)

            title = self.tr("hint_title")
            sub = self.tr("hint_subtitle")
            try:
                cell.setText(title, sub, False, False)
            except Exception:
                try:
                    cell.setText(title, sub)
                except Exception:
                    pass

            from android_utils import OnClickListener
            links = self._get_links()
            url = str(links.get("channel_url") or "https://t.me/MaxExteraPlugins")

            def _on_click(v):
                self._recheck_on_resume = True
                self._open_url(url, v)

            def _on_close(v):
                self._dismiss_hint_forever(top_panel, cell)

            cell.setOnClickListener(OnClickListener(_on_click))
            try:
                cell.setOnCloseListener(OnClickListener(_on_close))
            except Exception:
                pass
            try:
                cell.updateColors()
            except Exception:
                pass
            try:
                if hasattr(top_panel, "setViewVisible"):
                    top_panel.setViewVisible(cell, True)
                else:
                    cell.setVisibility(View.VISIBLE)
            except Exception:
                pass
        except Exception:
            pass

    def _check_initial_subscription_flow(self):
        def flow():
            try:
                if self._stopped or self._is_globally_dismissed() or self._is_globally_subscribed():
                    return
                if self.is_subscribed():
                    self._set_g_bool("sub_was_subscribed", True)
                    try:
                        self.plugin.set_setting("was_subscribed", True)
                    except Exception:
                        pass
                    self._unhook_dialogs()
                    return
                if self._stopped or self._is_globally_dismissed():
                    return
                self._not_sub_verified = True
                def _ui():
                    try:
                        if self._stopped or self._is_globally_dismissed() or self._is_globally_subscribed():
                            return
                        frag = self._get_current_dialogs_fragment()
                        if frag is not None:
                            self._show_hint_on_fragment(frag)
                    except Exception:
                        pass
                from android_utils import run_on_ui_thread
                run_on_ui_thread(_ui)
            except Exception:
                pass
        from client_utils import run_on_queue, EXTERNAL_NETWORK_QUEUE
        run_on_queue(flow, EXTERNAL_NETWORK_QUEUE, 1500)



class ReadAnyPlugin(BasePlugin):
    def on_app_event(self, event_type):
        if hasattr(self, "_author_helper"):
            self._author_helper.on_event(event_type)

    MODE_READ_SELECTED = 0
    MODE_EXCLUDE_SELECTED = 1

    def on_plugin_load(self):
        self._author_helper = AuthorChannelHelper(self, icon_sticker="MaxExteraPluginsStickers/13")
        self._author_helper.on_load()
        self._observer = None
        self._observer_registered = False
        self._obs_account = None
        self._selected_chats_cache = None
        self._injected_btn = None
        self._home_fragment_ref = None
        self._alive = True
        self._sliding_open = False
        self._sliding_watcher_active = False
        self._actionbar_hooks_installed = False
        self._inject_gen = 0

        if self.get_setting("show_in_actionbar", False):
            self._setup_actionbar_hooks()

        if self.get_setting("show_in_drawer", True):
            self._add_drawer_item()

        self.add_menu_item(
            MenuItemData(
                menu_type=MenuItemType.CHAT_ACTION_MENU,
                text="Добавить в Read Any",
                on_click=self._on_add_chat_click,
                icon="msg_markread",
                item_id="read_any_add_chat",
            )
        )

        if self.get_setting("auto_read", False):
            self._start_auto_read()

    def on_plugin_unload(self):
        if hasattr(self, "_author_helper"):
            self._author_helper.on_unload()
        self._alive = False
        self._sliding_watcher_active = False
        self._inject_gen += 1
        self._stop_auto_read()
        self._remove_actionbar_button()
        self._selected_chats_cache = None
        self._injected_btn = None
        self._home_fragment_ref = None

    def _remove_actionbar_button(self):
        frag_ref = getattr(self, "_home_fragment_ref", None)
        btn_ref = getattr(self, "_injected_btn", None)
        self._injected_btn = None

        def do_remove():
            try:
                frag = frag_ref or _find_home_fragment()
                if frag is not None:
                    ab = frag.getActionBar()
                    if ab is not None:
                        menu = ab.createMenu()
                        if menu is not None:
                            item = menu.getItem(BUTTON_ID)
                            if item is not None:
                                menu.removeView(item)
            except Exception:
                pass
            try:
                if btn_ref is not None:
                    parent = btn_ref.getParent()
                    if parent is not None:
                        parent.removeView(btn_ref)
            except Exception:
                pass

        run_on_ui_thread(do_remove)

    def _on_actionbar_toggle(self, enabled: bool):
        if enabled:
            self._setup_actionbar_hooks()
        else:
            self._inject_gen += 1
            self._remove_actionbar_button()

    def _setup_actionbar_hooks(self):
        if not getattr(self, "_actionbar_hooks_installed", False):
            try:
                dialogs_clazz = find_class("org.telegram.ui.DialogsActivity")
                if dialogs_clazz:
                    try:
                        self.hook_all_methods(dialogs_clazz, "createView", DialogsCreateViewHook(self))
                    except Exception:
                        pass
                    try:
                        self.hook_all_methods(dialogs_clazz, "onResume", DialogsResumeHook(self))
                    except Exception:
                        pass
                    try:
                        self.hook_all_methods(dialogs_clazz, "onBecomeFullyVisible", DialogsFullyVisibleHook(self))
                    except Exception:
                        pass
            except Exception:
                pass

            try:
                rsc_clazz = find_class("org.telegram.ui.RightSlidingDialogContainer")
                if rsc_clazz:
                    self.hook_all_methods(rsc_clazz, "presentFragment", SlidingPresentHook(self))
                    self.hook_all_methods(rsc_clazz, "finishPreview", SlidingFinishPreviewHook(self))
            except Exception:
                pass
            self._actionbar_hooks_installed = True

        self._start_inject_loop()

    def _start_inject_loop(self):
        self._inject_gen += 1
        gen = self._inject_gen
        delays = [500, 1500, 3000, 6000, 10000]
        for d in delays:
            run_on_ui_thread(lambda g=gen: self._try_inject_gen(g), d)

    def _try_inject_gen(self, gen):
        if gen != self._inject_gen or not self._alive:
            return
        self._try_inject()

    def _try_inject(self):
        if not self.get_setting("show_in_actionbar", False):
            return True
        try:
            fragment = _find_home_fragment()
            if fragment is not None:
                return self._inject_button(fragment)
        except Exception:
            pass
        return False

    def _on_sliding_opened(self):
        self._sliding_open = True
        try:
            btn = self._injected_btn
            if btn is not None:
                from android.view import View
                btn.setVisibility(View.GONE)
        except Exception:
            pass
        self._start_sliding_watcher()

    def _on_sliding_closed(self):
        self._sliding_open = False
        self._start_sliding_watcher()

    def _start_sliding_watcher(self):
        if getattr(self, "_sliding_watcher_active", False):
            return
        self._sliding_watcher_active = True

        def watch():
            if not self._alive:
                self._sliding_watcher_active = False
                return
            frag = self._home_fragment_ref
            if frag is None:
                self._sliding_open = False
                self._sliding_watcher_active = False
                return
            if _has_sliding_fragment(frag):
                self._sliding_open = True
                try:
                    btn = self._injected_btn
                    if btn is not None:
                        from android.view import View
                        btn.setVisibility(View.GONE)
                except Exception:
                    pass
                run_on_ui_thread(watch, 300)
            else:
                self._sliding_open = False
                self._sliding_watcher_active = False
                try:
                    btn = self._injected_btn
                    if btn is not None and self.get_setting("show_in_actionbar", False):
                        from android.view import View
                        btn.setVisibility(View.VISIBLE)
                except Exception:
                    pass

        run_on_ui_thread(watch, 350)

    def _inject_button(self, fragment):
        try:
            if not self.get_setting("show_in_actionbar", False):
                return True
            if not _is_home_dialogs(fragment):
                return False
            actionBar = fragment.getActionBar()
            if not actionBar:
                return False
            menu = actionBar.createMenu()
            if menu is None:
                return False
            existing = menu.getItem(BUTTON_ID)
            if existing is not None:
                self._injected_btn = existing
                self._home_fragment_ref = fragment
                return True
            R_drawable = jclass("org.telegram.messenger.R$drawable")
            item = menu.addItem(BUTTON_ID, R_drawable.msg_markread)
            menu.removeView(item)
            idx = max(0, menu.getChildCount() - 2)
            menu.addView(item, idx)
            item.setOnClickListener(
                OnClickListener(lambda v: self._read_selected())
            )
            self._injected_btn = item
            self._home_fragment_ref = fragment
            if self._sliding_open:
                from android.view import View
                item.setVisibility(View.GONE)
            return True
        except Exception:
            return False

    def _get_mode(self) -> int:
        return self.get_setting("read_mode", self.MODE_READ_SELECTED)

    def _is_exclude_mode(self) -> bool:
        return self._get_mode() == self.MODE_EXCLUDE_SELECTED

    @staticmethod
    def _make_key(dialog_id, topic_id=None):
        if topic_id:
            return f"{dialog_id}:{topic_id}"
        return str(dialog_id)

    @staticmethod
    def _parse_key(key):
        if ":" in key:
            parts = key.split(":", 1)
            return int(parts[0]), int(parts[1])
        return int(key), None

    def _get_selected_chats(self) -> dict:
        cache = getattr(self, "_selected_chats_cache", None)
        if cache is not None:
            return cache
        raw = self.get_setting("selected_chats", "{}")
        try:
            parsed = json.loads(raw) if isinstance(raw, str) else raw
            if not isinstance(parsed, dict):
                parsed = {}
        except Exception:
            parsed = {}
        self._selected_chats_cache = parsed
        return parsed

    def _save_selected_chats(self, chats: dict):
        self._selected_chats_cache = dict(chats)
        self.set_setting("selected_chats", json.dumps(self._selected_chats_cache), reload_settings=True)

    def _add_chat(self, dialog_id: int, name: str, chat_type: str = "chat",
                  topic_id=None, topic_name: str = ""):
        chats = self._get_selected_chats()
        key = self._make_key(dialog_id, topic_id)
        entry = {"name": name, "type": chat_type}
        if topic_id:
            entry["topic_id"] = topic_id
            if topic_name:
                entry["topic_name"] = topic_name
        chats[key] = entry
        self._save_selected_chats(chats)

    def _remove_chat(self, key: str):
        chats = self._get_selected_chats()
        if key in chats:
            del chats[key]
            self._save_selected_chats(chats)

    def _is_selected(self, key: str) -> bool:
        return key in self._get_selected_chats()

    def _get_java_field(self, obj, field_name):
        try:
            clazz = obj.getClass()
            while clazz is not None:
                try:
                    field = clazz.getDeclaredField(field_name)
                    field.setAccessible(True)
                    return field.get(obj)
                except Exception:
                    clazz = clazz.getSuperclass()
        except Exception:
            pass
        return None

    def _extract_topic_info(self, context: Dict[str, Any]):
        dialog_id = context.get("dialog_id")
        fragment = context.get("fragment")
        topic_id = None
        topic_name = None

        if not dialog_id:
            chat = context.get("chat")
            user = context.get("user")
            if chat:
                dialog_id = -getattr(chat, "id", 0)
            elif user:
                dialog_id = getattr(user, "id", 0)

        if fragment is not None:
            try:
                ChatActivity = jclass("org.telegram.ui.ChatActivity")
                if isinstance(fragment, ChatActivity):
                    is_topic = getattr(fragment, "isTopic", None)
                    if is_topic is None:
                        is_topic = self._get_java_field(fragment, "isTopic")
                    if is_topic:
                        try:
                            topic_id = int(fragment.getTopicId())
                        except Exception:
                            tid = self._get_java_field(fragment, "topicId")
                            if tid:
                                topic_id = int(tid)
                        if topic_id:
                            topic_name = self._get_topic_name(dialog_id, topic_id)
            except Exception:
                pass

        return dialog_id, topic_id, topic_name

    def _get_topic_name(self, dialog_id, topic_id):
        try:
            mc = get_messages_controller()
            if mc is None:
                return None
            tc = mc.getTopicsController()
            if tc is None:
                return None
            chat_id = -dialog_id if dialog_id < 0 else dialog_id
            topic = tc.findTopic(chat_id, topic_id)
            if topic is not None:
                return getattr(topic, "title", None)
        except Exception:
            pass
        return None

    def _resolve_chat_name(self, context: Dict[str, Any]) -> str:
        chat = context.get("chat")
        if chat:
            return getattr(chat, "title", "Группа/Канал")
        user = context.get("user")
        if user:
            first = getattr(user, "first_name", "") or ""
            last = getattr(user, "last_name", "") or ""
            return f"{first} {last}".strip() or "Пользователь"
        return "Чат"

    def _resolve_chat_type(self, context: Dict[str, Any], is_topic: bool = False) -> str:
        if is_topic:
            return "topic"
        chat = context.get("chat")
        if chat:
            if getattr(chat, "forum", False):
                return "forum"
            if getattr(chat, "broadcast", False):
                return "channel"
            return "group"
        return "user"

    def _on_add_chat_click(self, context: Dict[str, Any]):
        dialog_id, topic_id, topic_name = self._extract_topic_info(context)

        if not dialog_id:
            BulletinHelper.show_error("Не удалось определить чат")
            return

        key = self._make_key(dialog_id, topic_id)

        if self._is_selected(key):
            chats = self._get_selected_chats()
            name = chats.get(key, {}).get("name", "Чат")
            self._remove_chat(key)
            BulletinHelper.show_success(f"«{name}» убран из Read Any")
            return

        chat_name = self._resolve_chat_name(context)
        is_topic = topic_id is not None
        chat_type = self._resolve_chat_type(context, is_topic)

        if is_topic:
            display_name = topic_name or f"Топик #{topic_id}"
            full_name = f"{chat_name} › {display_name}"
        else:
            full_name = chat_name

        self._add_chat(dialog_id, full_name, chat_type, topic_id, topic_name or "")
        BulletinHelper.show_success(f"«{full_name}» добавлен в Read Any")

    def _add_drawer_item(self):
        self.add_menu_item(
            MenuItemData(
                menu_type=MenuItemType.DRAWER_MENU,
                text="Прочитать выбранные",
                on_click=self._on_drawer_click,
                icon="msg_markread",
                item_id="read_any_drawer_btn",
            )
        )

    def _remove_drawer_item(self):
        self.remove_menu_item("read_any_drawer_btn")

    def _on_drawer_click(self, context: Dict[str, Any]):
        self._read_selected()

    def _create_observer(self):
        plugin = self
        NCDelegate = jclass("org.telegram.messenger.NotificationCenter$NotificationCenterDelegate")

        class Observer(dynamic_proxy(NCDelegate)):
            def __init__(self):
                super().__init__()

            def didReceivedNotification(self, notification_id, account, args):
                try:
                    NC = jclass("org.telegram.messenger.NotificationCenter")
                    if notification_id != NC.didReceiveNewMessages:
                        return
                    if args is None or len(args) < 1:
                        return
                    dialog_id = int(args[0])
                    if len(args) > 2 and args[2]:
                        return
                    plugin._auto_read_for_dialog(dialog_id, account)
                except Exception:
                    pass

        return Observer()

    def _start_auto_read(self):
        if self._observer_registered:
            return
        try:
            from org.telegram.messenger import NotificationCenter as NC, UserConfig
            acc = int(UserConfig.selectedAccount)
            self._observer = self._create_observer()
            nc = NC.getInstance(acc)
            nc.addObserver(self._observer, NC.didReceiveNewMessages)
            self._obs_account = acc
            self._observer_registered = True
            self._read_selected_silent()
        except Exception:
            pass

    def _stop_auto_read(self):
        if not self._observer_registered or self._observer is None:
            return
        try:
            from org.telegram.messenger import NotificationCenter as NC
            acc = getattr(self, "_obs_account", None)
            nc = NC.getInstance(acc) if acc is not None else get_notification_center()
            if nc is not None:
                nc.removeObserver(self._observer, NC.didReceiveNewMessages)
        except Exception:
            pass
        self._observer = None
        self._obs_account = None
        self._observer_registered = False

    def _auto_read_for_dialog(self, dialog_id, account=None):
        try:
            chats = self._get_selected_chats()
            if account is not None:
                from org.telegram.messenger import MessagesController
                mc = MessagesController.getInstance(int(account))
            else:
                mc = get_messages_controller()
            if mc is None:
                return

            if self._is_exclude_mode():
                self._auto_read_for_dialog_exclude(mc, dialog_id, chats, account)
            else:
                self._auto_read_for_dialog_include(mc, dialog_id, chats, account)
        except Exception:
            pass

    def _auto_read_for_dialog_include(self, mc, dialog_id, chats, account=None):
        if not chats:
            return

        did_str = str(dialog_id)

        if did_str in chats:
            info = chats[did_str]
            chat_type = info.get("type", "chat")
            if chat_type == "forum":
                run_on_ui_thread(lambda: mc.markAllTopicsAsRead(dialog_id))
            else:
                self._read_dialog_now(mc, dialog_id)
            return

        prefix = did_str + ":"
        for key, info in list(chats.items()):
            if key.startswith(prefix):
                _, topic_id = self._parse_key(key)
                if topic_id:
                    run_on_ui_thread(
                        lambda tid=topic_id: self._read_single_topic(mc, dialog_id, tid, account)
                    )

    def _auto_read_for_dialog_exclude(self, mc, dialog_id, chats, account=None):
        did_str = str(dialog_id)

        if did_str in chats:
            chat_type = chats[did_str].get("type", "chat")
            if chat_type == "forum":
                return
            return

        excluded_topics = {}
        prefix = did_str + ":"
        for key in list(chats.keys()):
            if key.startswith(prefix):
                _, topic_id = self._parse_key(key)
                if topic_id:
                    excluded_topics[topic_id] = True

        if excluded_topics:
            run_on_ui_thread(
                lambda: self._read_forum_except_topics(mc, dialog_id, excluded_topics, account)
            )
        else:
            dialog = mc.dialogs_dict.get(dialog_id)
            if dialog is not None:
                is_forum = False
                try:
                    is_forum = mc.isForum(dialog_id)
                except Exception:
                    pass
                if is_forum:
                    run_on_ui_thread(lambda: mc.markAllTopicsAsRead(dialog_id))
                else:
                    self._read_dialog_now(mc, dialog_id)

    def _read_dialog_now(self, mc, dialog_id):
        def do_read():
            try:
                dialog = mc.dialogs_dict.get(dialog_id)
                if dialog is not None:
                    top_msg = getattr(dialog, "top_message", 0)
                    last_date = getattr(dialog, "last_message_date", 0)
                    mc.markMentionsAsRead(dialog_id, 0)
                    mc.markDialogAsRead(
                        dialog_id, top_msg, top_msg,
                        last_date, False, 0, 0, True, 0
                    )
            except Exception:
                pass
        run_on_ui_thread(do_read)

    def _on_auto_read_toggle(self, enabled: bool):
        if enabled:
            self._start_auto_read()
        else:
            self._stop_auto_read()

    def _read_selected_silent(self):
        if self._is_exclude_mode():
            self._read_all_except_selected_silent()
        else:
            self._read_included_silent()

    def _read_included_silent(self):
        chats = self._get_selected_chats()
        if not chats:
            return

        try:
            mc = get_messages_controller()
            if mc is None:
                return

            for key, info in chats.items():
                try:
                    did, topic_id = self._parse_key(key)
                    chat_type = info.get("type", "chat")
                    if not topic_id:
                        topic_id = info.get("topic_id")

                    if chat_type == "forum" and not topic_id:
                        try:
                            mc.markAllTopicsAsRead(did)
                            continue
                        except Exception:
                            pass

                    if chat_type == "topic" and topic_id:
                        try:
                            self._read_single_topic(mc, did, int(topic_id))
                            continue
                        except Exception:
                            try:
                                mc.markAllTopicsAsRead(did)
                                continue
                            except Exception:
                                pass

                    dialog = mc.dialogs_dict.get(did)
                    if dialog is not None:
                        top_msg = getattr(dialog, "top_message", 0)
                        last_date = getattr(dialog, "last_message_date", 0)
                        mc.markMentionsAsRead(did, 0)
                        mc.markDialogAsRead(
                            did, top_msg, top_msg,
                            last_date, False, 0, 0, True, 0
                        )
                    else:
                        mc.markDialogAsRead(
                            did, 2147483647, 2147483647,
                            0, False, 0, 0, True, 0
                        )
                        mc.markMentionsAsRead(did, 0)

                except Exception:
                    pass
        except Exception:
            pass

    def _read_all_except_selected_silent(self):
        try:
            mc = get_messages_controller()
            if mc is None:
                return

            chats = self._get_selected_chats()
            dialogs_list = mc.getAllDialogs() if hasattr(mc, "getAllDialogs") else get_private_field(mc, "allDialogs")
            if dialogs_list is None:
                return

            excluded_dids = set()
            excluded_topics = {}
            for key, info in list(chats.items()):
                did, topic_id = self._parse_key(key)
                if topic_id:
                    if did not in excluded_topics:
                        excluded_topics[did] = set()
                    excluded_topics[did].add(topic_id)
                else:
                    excluded_dids.add(did)

            for i in range(dialogs_list.size()):
                try:
                    dialog = dialogs_list.get(i)
                    if (getattr(dialog, "unread_count", 0) == 0
                            and getattr(dialog, "unread_mentions_count", 0) == 0
                            and not getattr(dialog, "unread_mark", False)):
                        continue
                    did = int(dialog.id)

                    if did in excluded_dids:
                        continue

                    is_forum = False
                    try:
                        is_forum = mc.isForum(did)
                    except Exception:
                        pass

                    if is_forum and did in excluded_topics:
                        self._read_forum_except_topics(mc, did, {t: True for t in excluded_topics[did]})
                        continue

                    if is_forum:
                        mc.markAllTopicsAsRead(did)
                        continue

                    top_msg = getattr(dialog, "top_message", 0)
                    last_date = getattr(dialog, "last_message_date", 0)
                    mc.markMentionsAsRead(did, 0)
                    mc.markDialogAsRead(
                        did, top_msg, top_msg,
                        last_date, False, 0, 0, True, 0
                    )
                except Exception:
                    pass
        except Exception:
            pass

    def _read_selected(self):
        if self._is_exclude_mode():
            self._read_all_except_selected()
        else:
            self._read_included()

    def _read_included(self):
        chats = self._get_selected_chats()
        if not chats:
            return

        try:
            mc = get_messages_controller()
            if mc is None:
                BulletinHelper.show_error("MessagesController недоступен")
                return

            read_count = 0
            errors = []

            for key, info in chats.items():
                try:
                    did, topic_id = self._parse_key(key)
                    chat_type = info.get("type", "chat")
                    if not topic_id:
                        topic_id = info.get("topic_id")

                    if chat_type == "forum" and not topic_id:
                        try:
                            mc.markAllTopicsAsRead(did)
                            read_count += 1
                            continue
                        except Exception:
                            pass

                    if chat_type == "topic" and topic_id:
                        try:
                            self._read_single_topic(mc, did, int(topic_id))
                            read_count += 1
                            continue
                        except Exception:
                            try:
                                mc.markAllTopicsAsRead(did)
                                read_count += 1
                                continue
                            except Exception:
                                pass

                    dialog = mc.dialogs_dict.get(did)
                    if dialog is not None:
                        top_msg = getattr(dialog, "top_message", 0)
                        last_date = getattr(dialog, "last_message_date", 0)
                        mc.markMentionsAsRead(did, 0)
                        mc.markDialogAsRead(
                            did, top_msg, top_msg,
                            last_date, False, 0, 0, True, 0
                        )
                        read_count += 1
                    else:
                        mc.markDialogAsRead(
                            did, 2147483647, 2147483647,
                            0, False, 0, 0, True, 0
                        )
                        mc.markMentionsAsRead(did, 0)
                        read_count += 1

                except Exception:
                    name = info.get("name", key)
                    errors.append(name)

            if errors:
                run_on_ui_thread(
                    lambda: BulletinHelper.show_info(
                        f"Прочитано: {read_count}. Ошибки: {', '.join(errors)}"
                    )
                )
            else:
                run_on_ui_thread(
                    lambda: BulletinHelper.show_success(
                        f"Прочитано чатов: {read_count}"
                    )
                )

        except Exception as e:
            error_msg = str(e)
            run_on_ui_thread(
                lambda msg=error_msg: BulletinHelper.show_error(f"Ошибка: {msg}")
            )

    def _read_all_except_selected(self):
        try:
            mc = get_messages_controller()
            if mc is None:
                BulletinHelper.show_error("MessagesController недоступен")
                return

            chats = self._get_selected_chats()
            dialogs_list = mc.getAllDialogs() if hasattr(mc, "getAllDialogs") else get_private_field(mc, "allDialogs")
            if dialogs_list is None:
                return

            excluded_dids = set()
            excluded_topics = {}
            for key, info in list(chats.items()):
                did, topic_id = self._parse_key(key)
                if topic_id:
                    if did not in excluded_topics:
                        excluded_topics[did] = set()
                    excluded_topics[did].add(topic_id)
                else:
                    excluded_dids.add(did)

            read_count = 0
            errors = []

            for i in range(dialogs_list.size()):
                try:
                    dialog = dialogs_list.get(i)
                    if (getattr(dialog, "unread_count", 0) == 0
                            and getattr(dialog, "unread_mentions_count", 0) == 0
                            and not getattr(dialog, "unread_mark", False)):
                        continue
                    did = int(dialog.id)

                    if did in excluded_dids:
                        continue

                    is_forum = False
                    try:
                        is_forum = mc.isForum(did)
                    except Exception:
                        pass

                    if is_forum and did in excluded_topics:
                        self._read_forum_except_topics(mc, did, {t: True for t in excluded_topics[did]})
                        read_count += 1
                        continue

                    if is_forum:
                        mc.markAllTopicsAsRead(did)
                        read_count += 1
                        continue

                    top_msg = getattr(dialog, "top_message", 0)
                    last_date = getattr(dialog, "last_message_date", 0)
                    mc.markMentionsAsRead(did, 0)
                    mc.markDialogAsRead(
                        did, top_msg, top_msg,
                        last_date, False, 0, 0, True, 0
                    )
                    read_count += 1
                except Exception:
                    errors.append(str(i))

            if errors:
                run_on_ui_thread(
                    lambda: BulletinHelper.show_info(
                        f"Прочитано: {read_count}. Ошибки: {len(errors)}"
                    )
                )
            else:
                run_on_ui_thread(
                    lambda: BulletinHelper.show_success(
                        f"Прочитано чатов: {read_count}"
                    )
                )

        except Exception as e:
            error_msg = str(e)
            run_on_ui_thread(
                lambda msg=error_msg: BulletinHelper.show_error(f"Ошибка: {msg}")
            )

    def _read_forum_except_topics(self, mc, dialog_id, excluded_topics_map, account=None):
        try:
            chat_id = -dialog_id if dialog_id < 0 else dialog_id
            tc = mc.getTopicsController()
            if tc is None:
                return

            topics = tc.getTopics(chat_id)
            if topics is None:
                return

            is_mono = False
            try:
                is_mono = mc.isMonoForum(dialog_id)
            except Exception:
                pass

            DialogObject = jclass("org.telegram.messenger.DialogObject")
            if account is not None:
                from org.telegram.messenger import MessagesStorage
                ms = MessagesStorage.getInstance(int(account))
            else:
                ms = get_messages_storage()

            for i in range(topics.size()):
                try:
                    topic = topics.get(i)
                    tid = getattr(topic, "id", 0)

                    if tid in excluded_topics_map:
                        continue

                    top_msg = getattr(topic, "top_message", 0)
                    top_message_obj = getattr(topic, "topMessage", None)
                    msg_date = getattr(top_message_obj, "date", 0) if top_message_obj else 0

                    if is_mono:
                        read_topic_id = DialogObject.getPeerDialogId(topic.from_id)
                    else:
                        read_topic_id = tid

                    mc.markDialogAsRead(
                        dialog_id, top_msg, 0,
                        msg_date, False, read_topic_id, 0, True, 0
                    )

                    if ms:
                        ms.updateRepliesMaxReadId(
                            chat_id, read_topic_id, top_msg, 0, True
                        )
                except Exception:
                    pass
        except Exception:
            pass

    def _read_single_topic(self, mc, dialog_id, topic_id, account=None):
        chat_id = -dialog_id if dialog_id < 0 else dialog_id
        tc = mc.getTopicsController()
        topic = tc.findTopic(chat_id, topic_id) if tc else None

        if topic is not None:
            top_msg = getattr(topic, "top_message", 0)
            top_message_obj = getattr(topic, "topMessage", None)
            msg_date = getattr(top_message_obj, "date", 0) if top_message_obj else 0

            is_mono = False
            try:
                is_mono = mc.isMonoForum(dialog_id)
            except Exception:
                pass

            if is_mono:
                DialogObject = jclass("org.telegram.messenger.DialogObject")
                read_topic_id = DialogObject.getPeerDialogId(topic.from_id)
            else:
                read_topic_id = topic_id

            mc.markDialogAsRead(
                dialog_id, top_msg, 0,
                msg_date, False, read_topic_id, 0, True, 0
            )

            if account is not None:
                from org.telegram.messenger import MessagesStorage
                ms = MessagesStorage.getInstance(int(account))
            else:
                ms = get_messages_storage()
            if ms:
                ms.updateRepliesMaxReadId(
                    chat_id, read_topic_id, top_msg, 0, True
                )
        else:
            mc.markDialogAsRead(
                dialog_id, 2147483647, 0,
                0, False, topic_id, 0, True, 0
            )

    def _on_drawer_toggle(self, enabled: bool):
        if enabled:
            self._add_drawer_item()
        else:
            self._remove_drawer_item()

    def _on_read_selected_click(self, view):
        self._read_selected()

    def _make_remove_handler(self, key, name):
        def handler(view):
            self._remove_chat(key)
            BulletinHelper.show_success(f"«{name}» убран из списка")
        return handler

    def _on_mode_change(self, new_index: int):
        pass

    def create_settings(self):
        try:
            items = self._inner_create_settings()
        except Exception:
            items = []
        if hasattr(self, '_author_helper'):
            return self._author_helper.append_settings(items)
        return items

    def _inner_create_settings(self):
        items = []

        items.append(Header(text="Действия"))
        items.append(
            Text(
                text="Прочитать выбранные",
                icon="msg_markread",
                on_click=self._on_read_selected_click,
            )
        )
        items.append(Divider())

        items.append(Header(text="Авточтение"))
        items.append(
            Switch(
                key="auto_read",
                text="Авто-прочтение",
                default=False,
                subtext="При включении новые сообщения в выбранных чатах будут автоматически помечаться как прочитанные",
                icon="msg_retry",
                on_change=self._on_auto_read_toggle,
            )
        )
        items.append(Divider())

        items.append(Header(text="Отображение кнопки прочтения"))
        items.append(
            Switch(
                key="show_in_drawer",
                text="Боковое меню",
                default=True,
                icon="msg_list",
                on_change=self._on_drawer_toggle,
            )
        )
        items.append(
            Switch(
                key="show_in_actionbar",
                text="Главный экран",
                default=False,
                icon="msg_pin",
                on_change=self._on_actionbar_toggle,
            )
        )
        items.append(Divider())

        chats = self._get_selected_chats()
        mode = self._get_mode()

        if mode == self.MODE_EXCLUDE_SELECTED:
            header_label = f"Исключённые чаты ({len(chats)})"
        else:
            header_label = f"Выбранные чаты ({len(chats)})"

        items.append(Header(text=header_label))

        items.append(
            Selector(
                key="read_mode",
                text="Режим работы",
                default=self.MODE_READ_SELECTED,
                items=["Прочитать выбранные", "Исключить выбранные"],
                icon="msg_customize",
                on_change=self._on_mode_change,
            )
        )

        if chats:
            type_icons = {
                "user": "msg_contacts",
                "group": "msg_groups",
                "channel": "msg_channel",
                "forum": "msg_discussion",
                "topic": "msg_topic_create",
            }
            type_labels = {
                "user": "Личные сообщения",
                "group": "Группа",
                "channel": "Канал",
                "forum": "Форум (все топики)",
                "topic": "Топик форума",
            }

            for key, info in chats.items():
                name = info.get("name", f"Чат {key}")
                chat_type = info.get("type", "chat")
                icon = type_icons.get(chat_type, "msg_discussion")
                label = type_labels.get(chat_type, "Чат")

                items.append(
                    Text(
                        text=name,
                        subtext=f"{label} • Нажмите чтобы удалить",
                        icon=icon,
                        red=False,
                        on_click=self._make_remove_handler(key, name),
                    )
                )

        if mode == self.MODE_EXCLUDE_SELECTED:
            items.append(Divider(text="Будут прочитаны ВСЕ чаты кроме указанных выше. Добавляйте исключения через меню (⋮) внутри нужного чата или топика"))
        else:
            items.append(Divider(text="Добавляйте чаты через меню (⋮) внутри нужного чата или топика"))

        return items
