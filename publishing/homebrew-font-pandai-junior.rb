cask "font-pandai-junior" do
  version "1.0.0"
  sha256 "53754a8a2bef1e69dac79477483b960aa04bcdd4e3b73fe5ac22b080f6ae5cab"

  url "https://github.com/p-n-ai/font-pandai-junior/releases/download/v#{version}/PandaiJunior-1.000.zip"
  name "Pandai Junior"
  desc "Literacy typeface for Malaysian school children, for Rumi and Jawi"
  homepage "https://github.com/p-n-ai/font-pandai-junior"

  livecheck do
    url :url
    strategy :github_latest
  end

  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-Light.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-LightItalic.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-Regular.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-Italic.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-Medium.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-MediumItalic.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-SemiBold.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-SemiBoldItalic.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-Bold.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJunior-BoldItalic.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJuniorDashed-Regular.ttf"
  font "PandaiJunior-1.000/fonts/ttf/PandaiJuniorOutline-Regular.ttf"

  # No zap stanza required
end
