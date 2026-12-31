const path = require("node:path")

module.exports = {
  reactStrictMode: true,
  output: "export",
  turbopack: { root: path.resolve(__dirname, "..") },
}
