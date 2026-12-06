import os
import unittest

from lucky_calc.audio import AudioManager, BackgroundMusic, Sounds, find_track


class AudioTests(unittest.TestCase):

  def test_find_track(self):
    track = find_track()
    self.assertIsNotNone(track)
    self.assertEqual(os.path.basename(track), "Konata no Theme, (Futsu Version).mp3")

  def test_music_player_commands(self):
    bgm = BackgroundMusic(path="/tmp/-track.mp3", volume=0.4)
    bgm._cmd = ["/usr/bin/mpv", "--no-video", "--really-quiet"]
    bgm._player_name = "mpv"
    self.assertEqual(
        bgm._build_player_cmd(),
        ["/usr/bin/mpv", "--no-video", "--really-quiet", "--volume=40", "--", "/tmp/-track.mp3"],
    )
    bgm._cmd = ["/usr/bin/ffplay", "-nodisp"]
    bgm._player_name = "ffplay"
    self.assertEqual(
        bgm._build_player_cmd(),
        ["/usr/bin/ffplay", "-nodisp", "-volume", "40", "-i", "/tmp/-track.mp3"],
    )
    bgm._cmd = ["/usr/bin/mpg123", "-q"]
    bgm._player_name = "mpg123"
    self.assertEqual(
        bgm._build_player_cmd(),
        ["/usr/bin/mpg123", "-q", "-f", str(int(0.4 * 32768)), "--", "/tmp/-track.mp3"],
    )
    bgm._cmd = ["/usr/bin/cvlc", "-q"]
    bgm._player_name = "cvlc"
    self.assertEqual(
        bgm._build_player_cmd(),
        ["/usr/bin/cvlc", "-q", "--gain=0.40", "--", "/tmp/-track.mp3"],
    )
    bgm._cmd = ["/usr/bin/afplay"]
    bgm._player_name = "afplay"
    self.assertEqual(
        bgm._build_player_cmd(),
        ["/usr/bin/afplay", "-v", "0.40", "--", "/tmp/-track.mp3"],
    )

  def test_sfx_commands_and_close(self):
    sfx = Sounds()
    sfx._cmd = ["/usr/bin/ffplay", "-nodisp"]
    sfx._player_name = "ffplay"
    self.assertEqual(
        sfx._build_cmd("/tmp/-click.mp3"),
        ["/usr/bin/ffplay", "-nodisp", "-i", "/tmp/-click.mp3"],
    )
    sfx._cmd = ["/usr/bin/mpv", "--no-video"]
    sfx._player_name = "mpv"
    self.assertEqual(
        sfx._build_cmd("/tmp/-click.mp3"),
        ["/usr/bin/mpv", "--no-video", "--", "/tmp/-click.mp3"],
    )
    sfx.close()
    mgr = AudioManager(enable_music=False)
    mgr.close()


if __name__ == "__main__":
  unittest.main()
