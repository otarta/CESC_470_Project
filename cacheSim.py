import random

CACHE_SIZE = 32 * 1024      
BLOCK_SIZE = 64             
HIT_TIME = 1               
MISS_PENALTY = 100          
SEED = 470                  


SEQ_BYTES = 256 * 1024     
CONFLICT_BLOCKS = 12        
CONFLICT_ROUNDS = 10_000   


class Cache:
    
    def __init__(self, cache_size, block_size, associativity, name, seed=SEED):

        self.cache_size = cache_size
        self.block_size = block_size
        self.associativity = associativity
        self.name = name

        self.num_lines = cache_size // block_size

        self.num_sets = self.num_lines // associativity

        self.offset_bits = block_size.bit_length() - 1
        self.index_bits = self.num_sets.bit_length() - 1
        self.index_mask = self.num_sets - 1

        self.tags = [[None] * associativity for _ in range(self.num_sets)]
        self.filled = [0] * self.num_sets

        self.where = [{} for _ in range(self.num_sets)]

        self.rng = random.Random(seed)  
        self.hits = 0
        self.misses = 0

    def split_address(self, address):
        offset = address & (self.block_size - 1)
        index = (address >> self.offset_bits) & self.index_mask
        tag = address >> (self.offset_bits + self.index_bits)
        return tag, index, offset

    def access(self, address):
        tag, index, _ = self.split_address(address)
        lines = self.where[index]

        if tag in lines:                     
            self.hits += 1
            return True

        self.misses += 1                     
        if self.filled[index] < self.associativity:
            way = self.filled[index]         
            self.filled[index] += 1
        else:
            way = self.rng.randrange(self.associativity)   
            del lines[self.tags[index][way]]

        self.tags[index][way] = tag
        lines[tag] = way
        return False

    def get_results(self):
        total = self.hits + self.misses
        hit_ratio = self.hits / total if total else 0.0       
        miss_ratio = 1 - hit_ratio                           
        amat = HIT_TIME + miss_ratio * MISS_PENALTY           

        return {
            "name": self.name,
            "sets": self.num_sets,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": hit_ratio * 100,
            "miss_rate": miss_ratio * 100,
            "amat": amat,
        }


def sequential_trace(num_bytes=SEQ_BYTES):
    return range(num_bytes)


def conflict_trace(num_blocks=CONFLICT_BLOCKS, rounds=CONFLICT_ROUNDS,
                   cache_size=CACHE_SIZE):

    return [block * cache_size
            for _ in range(rounds)
            for block in range(num_blocks)]


def build_caches():
    caches = [Cache(CACHE_SIZE, BLOCK_SIZE, ways, name)
              for ways, name in [(1, "Direct-Mapped (1-way)"),
                                 (2, "2-Way Set-Assoc."),
                                 (4, "4-Way Set-Assoc."),
                                 (8, "8-Way Set-Assoc."),
                                 (16, "16-Way Set-Assoc.")]]
    caches.append(Cache(CACHE_SIZE, BLOCK_SIZE,
                        CACHE_SIZE // BLOCK_SIZE, "Fully Associative"))
    return caches


def run_workload(trace):
    caches = build_caches()         
    for address in trace:
        for cache in caches:
            cache.access(address)
    return [cache.get_results() for cache in caches]


def print_results(title, total_accesses, results):
    width = 99
    print(f"\n{title}  ({total_accesses:,} accesses)")
    print("-" * width)
    print(f"{'Cache Type':<24}{'Sets':<8}{'Hits':<12}{'Misses':<12}"
          f"{'Hit Rate (%)':<16}{'Miss Rate (%)':<16}{'AMAT (cycles)':<14}")
    print("-" * width)
    for r in results:
        print(f"{r['name']:<24}{r['sets']:<8}{r['hits']:<12}{r['misses']:<12}"
              f"{r['hit_rate']:<16.2f}{r['miss_rate']:<16.2f}{r['amat']:<14.2f}")
    print("-" * width)

def run_self_tests():
    def run(ways, trace):
        c = Cache(CACHE_SIZE, BLOCK_SIZE, ways, "test")
        for a in trace:
            c.access(a)
        return c.hits, c.misses

   
    assert run(1, range(64)) == (63, 1)
    
    assert run(1, [0, CACHE_SIZE, 0]) == (0, 3)
    
    assert run(2, [0, CACHE_SIZE, 0, CACHE_SIZE]) == (2, 2)
    
    assert run(CACHE_SIZE // BLOCK_SIZE,
               [0, CACHE_SIZE, 2 * CACHE_SIZE, 0]) == (1, 3)
    
    c = Cache(CACHE_SIZE, BLOCK_SIZE, 1, "test")
    assert c.split_address(0x12345) == (0x12345 >> 15, (0x12345 >> 6) & 0x1FF,
                                        0x12345 & 0x3F)


def main():
    run_self_tests()

    print(f"Cache Size: {CACHE_SIZE // 1024} KB "
          f"({CACHE_SIZE // BLOCK_SIZE} lines)")
    print(f"Block Size: {BLOCK_SIZE} bytes")
    print("Replacement Policy: Random (seed "
          f"{SEED}; direct-mapped has no choice)")
    print(f"AMAT = t_hit + miss_rate * t_miss  "
          f"(t_hit = {HIT_TIME}, t_miss = {MISS_PENALTY} cycles)")

    seq = sequential_trace()
    print_results("SEQUENTIAL ACCESS WORKLOAD", len(seq), run_workload(seq))

    conflict = conflict_trace()
    print_results(f"CONFLICT-MISS WORKLOAD ({CONFLICT_BLOCKS} blocks, same set)",
                  len(conflict), run_workload(conflict))


if __name__ == "__main__":
    main()