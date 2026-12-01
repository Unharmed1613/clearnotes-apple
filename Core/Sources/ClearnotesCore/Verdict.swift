public enum MarkerState: Equatable { case present(String), missing, failed(String) }
public enum Verdict: String { case first, kept, lost }

/// The file marker is the witness: its id wins when places disagree.
public func judge(_ markers: [String: MarkerState]) -> (verdict: Verdict, id: String?, lost: [String]) {
    func id(_ s: MarkerState?) -> String? { if case .present(let v)? = s { return v }; return nil }
    let reference = id(markers["file"]) ?? markers.keys.sorted().lazy.compactMap { id(markers[$0]) }.first
    let lost = markers.filter { _, state in
        if case .failed = state { return true }
        return reference != nil && id(state) != reference
    }.keys.sorted()
    if !lost.isEmpty { return (.lost, reference, lost) }
    return (reference == nil ? .first : .kept, reference, [])
}
