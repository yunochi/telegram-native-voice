"""Offline integration: test profile, actual Hermes hooks, classifier and audio encoder."""
import asyncio, os, sys, tempfile, subprocess
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

root = Path(__file__).resolve().parent
name = 'telegram-native-voice'

async def test(sample):
    from gateway.run_inbound import GatewayInboundMixin
    from gateway.run_inbound_native_media import consume_native_media
    from gateway.platforms.event import MessageType as T
    from gateway.config import PlatformConfig
    from hermes_cli.plugins import get_plugin_manager
    from plugins.platforms.telegram.adapter import TelegramAdapter
    from telegram import Message, Chat, User, Voice
    from datetime import datetime, timezone
    from agent.media_input import build_native_media_parts
    get_plugin_manager().discover_and_load()
    adapter = TelegramAdapter(PlatformConfig())
    runner = object.__new__(GatewayInboundMixin)
    runner._is_user_authorized_for_source = lambda s: True
    runner._session_key_for_source = lambda s: 'test_session'
    runner._reply_will_be_spoken = lambda s,t: False
    runner._resolve_session_agent_runtime = lambda **kw: ('test-model',{'provider':'test','api_mode':'codex_responses'})
    state=NS(persistent=NS(native_media={}))
    runner._session_state=runner._peek_session_state=lambda k: state
    runner.config=NS(multiplex_profiles=True)
    runner._resolve_profile_home_for_source=lambda src: Path(os.environ['HERMES_HOME'])
    def event(kind='private'):
        msg=Message(42,datetime.now(timezone.utc),Chat(123,kind),from_user=User(123,'Tester',False),voice=Voice('id','unique',2))
        e=adapter._build_message_event(msg,adapter._media_message_type(msg))
        e.media_urls=[str(sample)]; e.media_types=['audio/ogg']; e.reply_to_message_id='41'
        return e
    async def route(e):
        return await runner._hm_pre_gateway_dispatch_hook(e,e.source)
    with patch('agent.media_input.lookup_supports_audio',return_value=True), patch('agent.image_routing._lookup_supports_vision',return_value=False):
        for kind in ['private','supergroup']:
            e=await route(event(kind))
            assert e.message_type==T.AUDIO, ('expected native audio candidate',e.message_type)
            assert e.reply_to_message_id=='41' and (await route(e)) is e
            _,stt,audio,video=runner._classify_inbound_media(e,False)
            assert not stt and audio==[str(sample)]
            assert await runner._route_inbound_native_media(e.source,'test_session',audio,video)==([],[])
            media=consume_native_media(runner,'test_session')
            parts,bad=build_native_media_parts(e.text or '',audio_paths=media['audio'])
            assert not bad and any(p['type']=='input_audio' and p['input_audio']['data'] for p in parts),bad
        print('PASS: Hermes loader -> Telegram DM/group -> native audio part; reply, repeat')

    for verdict in [False,None]:
        with patch('agent.media_input.lookup_supports_audio',return_value=verdict), patch('agent.image_routing._lookup_supports_vision',return_value=False):
            e=await route(event())
            assert e.message_type==T.AUDIO, 'unsupported/unknown must stay a file'
            _,stt,audio,video=runner._classify_inbound_media(e,False)
            assert not stt and audio==[str(sample)]
            left,_=await runner._route_inbound_native_media(e.source,'test_session',audio,video)
            assert left==audio and not consume_native_media(runner,'test_session')
            assert 'audio file attachment' in runner._prepend_inbound_media_file_notes('',left,[])
    with patch.object(runner,'_decide_media_input_modes',return_value=('native','native')) as decide:
        for field,value in [('internal',True),('media_urls',[]),('media_types',['image/jpeg']),('_gateway_pending_stt_text','already done')]:
            e=event();setattr(e,field,value)
            assert (await route(e)).message_type==T.VOICE
        runner._is_user_authorized_for_source=lambda s:False
        assert (await route(event())).message_type==T.VOICE
        runner._is_user_authorized_for_source=lambda s:True
        runner._reply_will_be_spoken=lambda s,t:t==T.VOICE
        assert (await route(event())).message_type==T.AUDIO
        decide.assert_not_called()
    print('PASS: unsupported/unknown -> file note without STT; no hook lookup; voice-only -> AUDIO; guards OK')
    if len(sys.argv)>1:
        parts,bad=build_native_media_parts('',audio_paths=[sys.argv[1]])
        assert not bad and any(p['type']=='input_audio' for p in parts),bad
        print('PASS: supplied OGG -> input_audio locally')

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
        home=Path(tmp); os.environ['HERMES_HOME']=tmp
        sample=home/'test.ogg'
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','anullsrc=r=48000:cl=mono','-t','1','-c:a','libopus',str(sample)],check=True)
        if (root/'install.sh').exists(): subprocess.run(['bash',str(root/'install.sh'),'--copy-only'],check=True)
        (home/'config.yaml').write_text(f'plugins:\n  enabled: [{name}]\n')
        asyncio.run(test(sample))
