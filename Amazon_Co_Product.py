import os
import gzip
import requests
import networkx as nx
import matplotlib.pyplot as plt

# URLs for the datasets
GRAPH_URL = 'https://snap.stanford.edu/data/bigdata/communities/com-amazon.ungraph.txt.gz'
COMMUNITIES_URL = 'https://snap.stanford.edu/data/bigdata/communities/com-amazon.all.cmty.txt.gz'
METADATA_URL = 'https://snap.stanford.edu/data/bigdata/amazon/amazon-meta.txt.gz'

# Local file paths
DATA_DIR = 'amazon_data'
GRAPH_FILE = os.path.join(DATA_DIR, 'amazon_graph.txt.gz')
COMMUNITIES_FILE = os.path.join(DATA_DIR, 'amazon_communities.txt.gz')
METADATA_FILE = os.path.join(DATA_DIR, 'amazon_meta.txt.gz')

def download_file(url, dest):
    if os.path.exists(dest):
        print(f"Already exists: {dest}")
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print(f"Downloading {url} ...")
    headers = {'User-Agent': 'Mozilla/5.0'}  # Avoid 404 by mimicking browser
    resp = requests.get(url, stream=True, headers=headers)
    if resp.status_code != 200:
        raise RuntimeError(f"Bad response status {resp.status_code} for {url}")
    with open(dest, 'wb') as f:
        for chunk in resp.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
    print(f"Downloaded: {dest}")

def load_graph(path):
    G = nx.Graph()
    with gzip.open(path, 'rt') as f:
        for line in f:
            if line.startswith('#'):
                continue
            u, v = map(int, line.strip().split())
            G.add_edge(u, v)
    print("Graph:", G.number_of_nodes(), "nodes,", G.number_of_edges(), "edges")
    return G

def load_communities(path):
    comms = []
    with gzip.open(path, 'rt') as f:
        for line in f:
            comm = list(map(int, line.strip().split()))
            comms.append(set(comm))
    print("Communities count:", len(comms))
    return comms

def load_metadata(path):
    """
    Parses amazon-meta.txt.gz to get:
    titles = {product_id: product_title}
    categories = {product_id: product_category}
    """
    titles = {}
    categories = {}
    current_id = None

    with gzip.open(path, 'rt', encoding='latin1') as f:
        for line in f:
            line = line.strip()
            if line.startswith("Id:"):
                try:
                    current_id = int(line.split()[1])
                except:
                    current_id = None
            elif line.startswith("title:") and current_id is not None:
                titles[current_id] = line[len("title:"):].strip()
            elif line.startswith("group:") and current_id is not None:
                categories[current_id] = line[len("group:"):].strip()

    print(f"Metadata loaded: {len(titles)} titles, {len(categories)} categories")
    return titles, categories

def visualize(G, comms, titles=None, categories=None, target_size=300):
    # Find a community with at least target_size nodes
    sel = None
    for c in comms:
        if len(c) >= target_size:
            sel = c
            break
    if sel is None:
        print("No large community found.")
        return

    sub = G.subgraph(sel).copy()
    # Keep largest connected component if disconnected
    if not nx.is_connected(sub):
        largest_cc = max(nx.connected_components(sub), key=len)
        sub = sub.subgraph(largest_cc)

    print("Subgraph:", sub.number_of_nodes(), "nodes,", sub.number_of_edges(), "edges")

    pos = nx.spring_layout(sub, seed=42, k=0.15)

    deg = dict(sub.degree())
    sorted_deg = sorted(deg.items(), key=lambda x: x[1], reverse=True)
    num_labels = 200  # Label top 200 nodes

    labels = {}
    for node, _ in sorted_deg[:num_labels]:
        if titles and node in titles:
            label = titles[node]
        elif categories and node in categories:
            label = f"[{categories[node]}]"
        else:
            label = str(node)

        # Trim long labels for neatness
        if len(label) > 40:
            label = label[:37] + "..."
        labels[node] = label

    plt.figure(figsize=(20, 16))
    nx.draw_networkx_nodes(sub, pos, node_size=50, node_color='skyblue', alpha=0.9)
    nx.draw_networkx_edges(sub, pos, edge_color='gray', width=0.5, alpha=0.6)
    nx.draw_networkx_labels(sub, pos, labels=labels, font_size=6, font_color='black')

    plt.title(f"Amazon Product Co-purchasing Network Subgraph (Top {num_labels} labeled with product titles/categories)",fontsize=12, pad=5)
    plt.axis('on')
    plt.tight_layout()
    plt.show()

def main():
    # Download files if needed
    download_file(GRAPH_URL, GRAPH_FILE)
    download_file(COMMUNITIES_URL, COMMUNITIES_FILE)
    try:
        download_file(METADATA_URL, METADATA_FILE)
        titles, categories = load_metadata(METADATA_FILE)
    except Exception as e:
        print("Metadata download/load failed:", e)
        titles, categories = None, None

    G = load_graph(GRAPH_FILE)
    comms = load_communities(COMMUNITIES_FILE)

    visualize(G, comms, titles, categories)

if __name__ == '__main__':
    main()