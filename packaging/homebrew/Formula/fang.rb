class Fang < Formula
  desc "Fast ripgrep competitor written in Rattle with formally verified SIMD kernels"
  homepage "https://github.com/mikestangdevs/fang"
  license "MIT"

  on_linux do
    on_intel do
      url "https://github.com/mikestangdevs/fang/releases/download/v0.1.0/fang-v0.1.0-x86_64-unknown-linux-static.tar.gz"
      sha256 "6243ecdd88ff60af79740bf70d6d3df3d730f0b6709f2454e9e41fc9acc97143"
    end
  end

  def install
    bin.install "fang"
    man1.install "doc/fang.1"
    bash_completion.install "completions/fang.bash" => "fang"
    zsh_completion.install "completions/_fang"
    fish_completion.install "completions/fang.fish"
  end

  def caveats
    <<~EOS
      fang v0.1.0 ships a prebuilt static binary for Linux x86-64 with AVX2 only.
      macOS and ARM64 are not supported yet.
    EOS
  end

  test do
    (testpath/"test.txt").write("hello needle world\n")
    assert_match "fang 0.1.0", shell_output("#{bin}/fang --version")
    assert_match "1:hello needle world", shell_output("#{bin}/fang -n needle #{testpath}/test.txt")
  end
end
