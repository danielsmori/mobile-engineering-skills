import Foundation
import ImageIO

struct Evidence: Codable {
    let width: Int
    let height: Int
    let profile: String
}

guard CommandLine.arguments.count == 3 else {
    print("Usage: swift inspect.swift baseline.png actual.png")
    exit(2)
}
var images = [Evidence]()
for path in CommandLine.arguments.dropFirst() {
    guard let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
          let props = CGImageSourceCopyPropertiesAtIndex(source, 0, nil) as? [String: Any],
          let width = props[kCGImagePropertyPixelWidth as String] as? Int,
          let height = props[kCGImagePropertyPixelHeight as String] as? Int else {
        print("Cannot read image metadata at \(path)")
        exit(1)
    }
    images.append(Evidence(width: width, height: height,
                           profile: props[kCGImagePropertyProfileName as String] as? String ?? "unknown"))
}
let encoder = JSONEncoder()
encoder.outputFormatting = [.sortedKeys]
print(String(decoding: try encoder.encode(images), as: UTF8.self))
