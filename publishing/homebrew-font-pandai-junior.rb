cask "font-pandai-junior" do
  version "1.0.1"
  sha256 "8db2f903bcfc662bf7326e6a18c83f196567cdd438ddba684c0241aa10e759b1"

  url "https://github.com/p-n-ai/font-pandai-junior/releases/download/v#{version}/PandaiJunior-1.001.zip"
  name "Pandai Junior"
  desc "Literacy typeface for Malaysian school children, for Rumi and Jawi"
  homepage "https://github.com/p-n-ai/font-pandai-junior"

  livecheck do
    url :url
    strategy :github_latest
  end

  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-Light.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-LightItalic.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-Regular.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-Italic.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-Medium.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-MediumItalic.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-SemiBold.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-SemiBoldItalic.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-Bold.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJunior-BoldItalic.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJuniorDashed-Regular.ttf"
  font "PandaiJunior-1.001/fonts/ttf/PandaiJuniorOutline-Regular.ttf"

  # No zap stanza required
end
