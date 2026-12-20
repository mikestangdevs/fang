class Fang < Formula
  desc "Fast recursive regex and literal search across directories, written in Rattle"
  homepage "https://github.com/mikestangdevs/fang"
  license "MIT"

  on_linux do
    on_intel do
      url "https://github.com/mikestangdevs/fang/releases/download/v0.2.0/fang-v0.2.0-x86_64-unknown-linux-static.tar.gz"
      sha256 "7b3fe9bc936c200f193ea3b0962a3934499f1a60c8e8bc7b29007d12285dcb41"
    end
  end

  def install
    bin.install "fang"
    bin.install_symlink "fang" => "fg"
    man1.install "doc/fang.1"
    bash_completion.install "completions/fang.bash" => "fang"
    zsh_completion.install "completions/_fang"
    fish_completion.install "completions/fang.fish"
  end

  def caveats
    <<~EOS
      fang v0.2.0 ships a prebuilt static binary for Linux x86-64 with AVX2 only.
      macOS and ARM64 are not supported yet.

      fg is installed as a symlink to fang. fg is a shell builtin in bash, zsh
      and fish, so add this to your shell config to invoke fang as fg:
        alias fg='fang'
    EOS
  end

  test do
    (testpath/"test.txt").write("hello needle world\n")
    assert_match "fang 0.2.0", shell_output("#{bin}/fang --version")
    assert_match "1:hello needle world", shell_output("#{bin}/fang -n needle #{testpath}/test.txt")
    assert_match "needle", shell_output("#{bin}/fang -P '(?<=hello )[a-z]+' #{testpath}/test.txt")
  end
end
