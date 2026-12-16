// Negotiated vertex congestion on an arbitrary 3-D grid. Input and output
// vertices are the free cells adjacent to the physical machine sockets.
#include <algorithm>
#include <cstdlib>
#include <string>
#include <functional>
#include <iostream>
#include <limits>
#include <numeric>
#include <queue>
#include <random>
#include <vector>
using namespace std;
using Cost = long long;
using Path = vector<int>;

struct Grid {
    int plane, lift;
    vector<Path> adj;
    vector<int> use, parent;
    vector<Cost> history, dist;

    void mark(const Path& path, int delta) {
        for (int v : path) use[v] += delta;
    }

    Cost edge(int u, int v, int penalty) const {
        return 10 + (abs(v-u)==plane ? lift : 0)
               + (penalty ? history[v] + Cost(penalty)*use[v] : 0);
    }

    Cost score(const Path& path) const {
        Cost total = 0;
        for (size_t i=1; i<path.size(); ++i) {
            total += edge(path[i-1], path[i], 0);
            if (i>1 && path[i]-path[i-1]!=path[i-1]-path[i-2]) total += 2;
        }
        return total;
    }

    // Direction is a tie preference. One label per vertex keeps searches small.
    // Zero penalty means legal moves only, used after convergence.
    bool route(int src, int dst, int penalty, Path& path) {
        mark(path,-1);
        fill(dist.begin(),dist.end(),numeric_limits<Cost>::max());
        using Node = pair<Cost,int>;
        priority_queue<Node,vector<Node>,greater<Node>> q;
        q.push({0,src});
        dist[src]=0;
        while (!q.empty()) {
            auto [d,u]=q.top();
            q.pop();
            if (d!=dist[u]) continue;
            if (u==dst) {
                Path candidate;
                for (int v=dst;;v=parent[v]) {
                    candidate.push_back(v);
                    if (v==src) break;
                }
                reverse(candidate.begin(),candidate.end());
                if (penalty || score(candidate)<score(path)) path.swap(candidate);
                mark(path,1);
                return true;
            }
            for (int v : adj[u]) {
                if (!penalty && use[v]) continue;
                Cost nd=d+edge(u,v,penalty)+(u!=src && u-parent[u]!=v-u ? 2 : 0);
                if (nd<dist[v]) {
                    parent[v]=u;
                    dist[v]=nd;
                    q.push({nd,v});
                }
            }
        }
        mark(path,1);
        return false;
    }
};

int main() {
    int width,height,layers,count,steps,seed,lift,polish,vertical;
    if (!(cin>>width>>height>>layers>>count>>steps>>seed>>lift>>polish>>vertical)
        || width<3 || height<3 || width>4096 || height>4096 || layers<1 || layers>3
        || width*height*layers>2000000 || count<1 || count>100000) return 2;
    int plane=width*height, n=plane*layers;
    Grid grid{plane,lift,vector<Path>(n),vector<int>(n),vector<int>(n),
              vector<Cost>(n),vector<Cost>(n)};
    string cells;
    if (!(cin>>cells) || int(cells.size())!=n) return 2;
    // The caller includes an inaccessible border around each layer.
    for (int u=0;u<n;++u) if (cells[u]=='1') {
        for (int delta : {-1,1,-width,width,-plane,plane}) {
            int v=u+delta;
            if (!vertical && abs(delta)==plane) continue;
            if (v>=0 && v<n && cells[v]=='1') grid.adj[u].push_back(v);
        }
    }
    vector<int> a(count),b(count),ids(count);
    for (int i=0;i<count;++i) {
        if (!(cin>>a[i]>>b[i]) || min(a[i],b[i])<0 || max(a[i],b[i])>=n
            || cells[a[i]]!='1' || cells[b[i]]!='1') return 2;
    }
    vector<Path> paths(count);
    iota(ids.begin(),ids.end(),0);
    mt19937 rng(seed);
    int best=numeric_limits<int>::max();
    Path hot;
    for (int it=0;it<steps;++it) {
        shuffle(ids.begin(),ids.end(),rng);
        for (int i:ids) {
            auto& path=paths[i];
            if (it>3 && it%15 && none_of(path.begin(),path.end(),
                [&](int v){return grid.use[v]>1;})) continue;
            if (!grid.route(a[i],b[i],min(250,15+it*3),path)) {
                cout<<"blocked "<<i<<"\n";
                return 0;
            }
        }
        int conflicts=0;
        Path current;
        for (int v=0;v<n;++v) if (grid.use[v]>1) {
            conflicts+=grid.use[v]-1;
            grid.history[v]+=7*(grid.use[v]-1);
            current.push_back(v);
        }
        if (conflicts<best) {
            best=conflicts;
            hot=current;
        }
        if (conflicts) continue;
        // Lifts consume an extra layer and are expensive in the finished
        // blueprint. Raise their relative cost only after legal routing.
        grid.lift=4*lift;
        for (int pass=0;pass<polish;++pass) {
            shuffle(ids.begin(),ids.end(),rng);
            for (int i:ids) grid.route(a[i],b[i],0,paths[i]);
        }
        cout<<"ok "<<it+1<<"\n";
        for (auto& path:paths) {
            for (int v:path) cout<<v<<' ';
            cout<<'\n';
        }
        return 0;
    }
    cout<<"conflicts "<<best;
    for (int v:hot) cout<<' '<<v;
    cout<<'\n';
}
