class Fang < Formula
  desc "Recursively search directories for regex patterns at SIMD speed"
  homepage "https://github.com/mikestangdevs/fang"
  license "MIT"

  on_linux do
    on_intel do
      url "https://github.com/mikestangdevs/fang/releases/download/v0.2.1/fang-v0.2.1-x86_64-unknown-linux-static.tar.gz"
      sha256 "2fd6b9a7f5d922bd614e8a3d1c15eb83481a7c0efd3b06d459b482302bdbcfa6"
    end
  end

  # The v0.2.1 release tarball names the binary `fang`; install it as `fng`,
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
    assert_match "fang 0.2.1", shell_output("#{bin}/fng --version")
    assert_match "1:hello needle world", shell_output("#{bin}/fng -n needle #{testpath}/test.txt")
    assert_match "needle", shell_output("#{bin}/fng -P '(?<=hello )[a-z]+' #{testpath}/test.txt")
  end
end
