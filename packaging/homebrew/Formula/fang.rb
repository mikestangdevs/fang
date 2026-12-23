class Fang < Formula
  desc "Recursively search directories for regex patterns at SIMD speed"
  homepage "https://github.com/mikestangdevs/fang"
  license "MIT"

  on_linux do
    on_intel do
      url "https://github.com/mikestangdevs/fang/releases/download/v0.2.3/fang-v0.2.3-x86_64-unknown-linux-static.tar.gz"
      # sha256 is still the v0.2.2 tarball checksum; replace it with the checksum of the v0.2.3 tarball before this formula is published.
      sha256 "40bfc2d4fb3bc50b577d9f6059c1d86479e1c3e2818c05dd68851d012d49fbea"
    end
  end

  # The v0.2.3 release tarball names the binary `fang`; install it as `fng`,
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
    assert_match "fang 0.2.3", shell_output("#{bin}/fng --version")
    assert_match "1:hello needle world", shell_output("#{bin}/fng -n needle #{testpath}/test.txt")
    assert_match "needle", shell_output("#{bin}/fng -P '(?<=hello )[a-z]+' #{testpath}/test.txt")
  end
end
