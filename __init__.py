"""Let Hermes handle Telegram voice notes as audio attachments."""
import logging

log = logging.getLogger(__name__)


def register(ctx):
    async def route(event, gateway=None, **kwargs):
        from gateway.platforms.event import MessageType as T
        if event.message_type != T.VOICE or gateway is None:
            return
        try:
            src = event.source
            if (src.platform.value != 'telegram' or src.chat_type not in ('dm', 'group')
                    or src.is_bot or event.internal or not event.media_urls
                    or len(event.media_urls) != len(event.media_types)
                    or not all(t.startswith('audio/') for t in event.media_types)
                    or hasattr(event, '_gateway_pending_stt_text')
                    or getattr(event, '_gateway_pending_stt_clips', None)
                    or getattr(src, 'profile_route_rejected', False)):
                return
            # Dispatch precedes admission. Do not change events for unauthorized senders.
            if gateway._is_user_authorized_for_source(src) is not True:
                return
            event.message_type = T.AUDIO
            log.info('telegram-native-voice: routed voice as audio')
        except Exception as exc:
            log.warning('telegram-native-voice: leaving route unchanged (%s)', type(exc).__name__)

    ctx.register_hook('pre_gateway_dispatch', route)