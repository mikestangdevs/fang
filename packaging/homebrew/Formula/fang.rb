class Fang < Formula
  desc "Recursively search directories for regex patterns at SIMD speed"
  homepage "https://github.com/mikestangdevs/fang"
  license "MIT"

  on_linux do
    on_intel do
      url "https://github.com/mikestangdevs/fang/releases/download/v0.2.0/fang-v0.2.0-x86_64-unknown-linux-static.tar.gz"
      sha256 "7b3fe9bc936c200f193ea3b0962a3934499f1a60c8e8bc7b29007d12285dcb41"
    end
  end

  # The v0.2.0 release tarball names the binary `fang`; install it as `fng`,
  # fang's command name.
  def install
    bin.install "fang" => "fng"
    man1.install "doc/fang.1"
    bash_completion.install "completions/fang.bash" => "fng"
    zsh_completion.install "completions/_fang" => "_fng"
    fish_completion.install "completions/fang.fish" => "fng.fish"
  end

  test do
    (testpath/"test.txt").write("hello needle world\n")
    assert_match "fang 0.2.0", shell_output("#{bin}/fng --version")
    assert_match "1:hello needle world", shell_output("#{bin}/fng -n needle #{testpath}/test.txt")
    assert_match "needle", shell_output("#{bin}/fng -P '(?<=hello )[a-z]+' #{testpath}/test.txt")
  end
end
