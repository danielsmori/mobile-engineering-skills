struct Model: Codable {
    enum Key: CodingKey { case nickname }
    var nickname: String?
    var supplied: Bool

    init(from decoder: Decoder) throws {
        let box = try decoder.container(keyedBy: Key.self)
        supplied = box.contains(.nickname)
        nickname = try box.decodeIfPresent(String.self, forKey: .nickname)
    }

    func encode(to encoder: Encoder) throws {
        var box = encoder.container(keyedBy: Key.self)
        if supplied { try box.encode(nickname, forKey: .nickname) }
    }
}
