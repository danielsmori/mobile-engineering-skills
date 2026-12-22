import Foundation
import CoreGraphics
import ImageIO

func render(_ file: String, _ space: CFString, width: Int = 64, edit: Bool = false) {
    let context = CGContext(data: nil, width: width, height: 32, bitsPerComponent: 8,
                            bytesPerRow: 0, space: CGColorSpace(name: space)!,
                            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    context.setFillColor(red: 0.8, green: 0.2, blue: 0.1, alpha: 1)
    context.fill(CGRect(x: 0, y: 0, width: width, height: 32))
    if edit { context.clear(CGRect(x: 0, y: 0, width: 1, height: 1)) }
    let output = CGImageDestinationCreateWithURL(URL(fileURLWithPath: file) as CFURL,
                                                  "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(output, context.makeImage()!, nil)
    precondition(CGImageDestinationFinalize(output))
}
render("base.png", CGColorSpace.sRGB)
render("wide.png", CGColorSpace.displayP3)
render("edit.png", CGColorSpace.sRGB, edit: true)
render("large.png", CGColorSpace.sRGB, width: 128)
