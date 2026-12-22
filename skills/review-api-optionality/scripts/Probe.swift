import Foundation

// Supply a Codable type named Model in another source file.
@main enum Probe {
    static func main() throws {
        guard CommandLine.arguments.count == 3 else {
            print("Usage: probe key jsonValue")
            exit(2)
        }
        let key = CommandLine.arguments[1]
        let value = try JSONSerialization.jsonObject(
            with: Data(CommandLine.arguments[2].utf8), options: .fragmentsAllowed)
        guard !(value is NSNull) else { exit(2) }
        let cases: [(String, [String: Any])] = [
            ("absent", [:]), ("null", [key: NSNull()]), ("value", [key: value])
        ]
        for (label, input) in cases {
            let data = try JSONSerialization.data(withJSONObject: input)
            let model: Model
            do { model = try JSONDecoder().decode(Model.self, from: data) }
            catch { print("\(label) -> decode failed: \(error)"); continue }
            do {
                let encoder = JSONEncoder()
                encoder.outputFormatting = [.sortedKeys]
                print("\(label) -> \(String(decoding: try encoder.encode(model), as: UTF8.self))")
            } catch { print("\(label) -> encode failed: \(error)") }
        }
    }
}
