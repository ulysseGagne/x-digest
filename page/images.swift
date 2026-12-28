// Draws the page's two images from page/digest.json, so they always say what the page says:
//   images/apercu.png   2400 x 1260, for a link's preview
//   images/carre.png    2000 x 2000, for a CV or a site
// Run from the repository's folder, on a Mac: swift page/images.swift
import AppKit

struct Digest: Decodable {
    struct Post: Decodable { let id: String }
    struct Rule: Decodable { let kept: [Post] }
    let title: String
    let read: [Post]
    let rules: [Rule]
}

let digest = try JSONDecoder().decode(Digest.self, from: Data(contentsOf: URL(fileURLWithPath: "page/digest.json")))
let kept = Set(digest.rules[0].kept.map(\.id))
let ink = NSColor(srgbRed: 0.133, green: 0.133, blue: 0.133, alpha: 1)
let bar = NSColor(srgbRed: 0.81, green: 0.81, blue: 0.81, alpha: 1)
let black = NSColor(srgbRed: 0.067, green: 0.067, blue: 0.067, alpha: 1)

// Writes a text from « top » down, or with its middle there, and says where it ends.
func write(_ text: String, size: CGFloat, weight: NSFont.Weight, color: NSColor, x: CGFloat, top: CGFloat, width: CGFloat, height: CGFloat, tight: CGFloat = 0, middle: Bool = false) -> CGFloat {
    let style = NSMutableParagraphStyle()
    style.lineHeightMultiple = 0.95
    let words = NSAttributedString(string: text.replacingOccurrences(of: "'", with: "’"), attributes: [
        .font: NSFont.systemFont(ofSize: size, weight: weight), .foregroundColor: color, .paragraphStyle: style, .kern: -size * tight,
    ])
    let box = words.boundingRect(with: NSSize(width: width, height: 4000), options: [.usesLineFragmentOrigin])
    let top = middle ? top - box.height / 2 : top
    words.draw(with: NSRect(x: x, y: height - top - box.height, width: width, height: box.height), options: [.usesLineFragmentOrigin])
    return top + box.height
}

func image(_ name: String, width: CGFloat, height: CGFloat, title: CGFloat, margin: CGFloat, stop: CGFloat) throws {
    let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(width), pixelsHigh: Int(height), bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bitmap)
    NSColor.white.setFill()
    NSRect(x: 0, y: 0, width: width, height: height).fill()
    let inside = width - 2 * margin

    var y = write(digest.title, size: title, weight: .bold, color: ink, x: margin, top: margin * 0.8, width: inside, height: height, tight: 0.022)
    y = write("Une IA a lu \(digest.read.count) publications. Elle en garde \(kept.count).", size: title * 0.4, weight: .medium, color: ink, x: margin, top: y + title * 0.18, width: inside, height: height)

    // One line for each post read, the kept ones tall, as on the page
    let top = y + title * 0.45, tall = (height - stop) - top - title * 0.45, step = inside / CGFloat(digest.read.count)
    for (i, post) in digest.read.enumerated() {
        let high = kept.contains(post.id)
        (high ? ink : bar).setFill()
        let h = tall * (high ? 1 : 0.38)
        NSRect(x: margin + CGFloat(i) * step, y: height - top - tall, width: step * 0.72, height: h).fill()
    }

    black.setFill()
    NSRect(x: 0, y: 0, width: width, height: stop).fill()
    let end = title * 0.72
    _ = write(width > height ? "C'est tout pour aujourd'hui." : "C'est tout\npour aujourd'hui.", size: end, weight: .bold, color: .white, x: margin, top: height - stop / 2, width: inside, height: height, tight: 0.018, middle: true)

    try bitmap.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "images/\(name).png"))
    print("images/\(name).png")
}

try image("apercu", width: 2400, height: 1260, title: 164, margin: 130, stop: 370)
try image("carre", width: 2000, height: 2000, title: 230, margin: 150, stop: 560)
