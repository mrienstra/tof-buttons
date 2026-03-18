from unittest.mock import MagicMock, patch

from dog_talk.models import ButtonConfig


class TestAudioDisabled:
    def test_no_pygame_calls_when_disabled(self):
        from dog_talk.audio import AudioPlayer

        player = AudioPlayer(enabled=False)
        # These should all be no-ops
        player.initialize([ButtonConfig("A", "h.wav", "b.wav")])
        player.play_hover("A")
        player.stop_hover()
        player.play_boop("A")
        player.close()


class TestAudioEnabled:
    @patch("pygame.mixer")
    def test_initialize_sets_up_channels(self, mock_mixer):
        # Re-import so the module picks up the mocked pygame.mixer
        import importlib
        import dog_talk.audio
        importlib.reload(dog_talk.audio)

        mock_mixer.Channel.side_effect = lambda n: MagicMock(name=f"ch{n}")
        player = dog_talk.audio.AudioPlayer(enabled=True)
        buttons = [ButtonConfig("A", "h.wav", "b.wav")]
        player.initialize(buttons)
        mock_mixer.init.assert_called_once()
        mock_mixer.set_num_channels.assert_called_once_with(2)

    @patch("pygame.mixer")
    def test_play_boop_stops_hover(self, mock_mixer):
        import importlib
        import dog_talk.audio
        importlib.reload(dog_talk.audio)

        hover_ch = MagicMock()
        boop_ch = MagicMock()
        mock_mixer.Channel.side_effect = [hover_ch, boop_ch]
        mock_mixer.Sound.return_value = MagicMock()

        player = dog_talk.audio.AudioPlayer(enabled=True)
        player.initialize([ButtonConfig("A", "h.wav", "b.wav")])
        player.play_boop("A")

        hover_ch.stop.assert_called()
        boop_ch.play.assert_called_once()
