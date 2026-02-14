(Concentrate-assessment) PS D:\Assessment\Concentrate-assessment> & d:/Assessment/Concentrate-assessment/.venv/Scripts/python.exe d:/Assessment/Concentrate-assessment/smart_assistant.py
Smart Assistant (Concentrate API)
  Each message is classified by an LLM before routing.
  SIMPLE -> OpenAI gpt-4o-mini | COMPLEX -> Anthropic claude-haiku-4-5
  Type 'quit' to exit.

You: hi
  [classifier verdict: SIMPLE -> openai/gpt-4o-mini]
Assistant: Hello! How can I assist you today?
  [model: openai/gpt-4o-mini | in=8 out=10 total=18]

You: can 
  [classifier verdict: SIMPLE -> openai/gpt-4o-mini]
Assistant: It looks like your message got cut off. What would you like to ask or say?
  [model: openai/gpt-4o-mini | in=26 out=19 total=45]

You: can you explain me djikstra algo
  [classifier verdict: COMPLEX -> anthropic/claude-haiku-4-5]
Assistant: # Dijkstra's Algorithm Explained

Dijkstra's algorithm finds the **shortest path** from a starting node to all other nodes in a weighted graph.

## How It Works

1. **Start** at a source node (distance = 0)
2. **Mark all other nodes** with infinite distance
3. **Visit unvisited neighbors** of the current node
4. **Update distances** if a shorter path is found
5. **Move to the unvisited node** with the smallest distance
6. **Repeat** until all nodes are visited

## Example

```
Graph:
    A --1-- B
    |       |
    4       2
    |       |
    C --3-- D

Starting from A:
- A: 0
- B: 1 (via A)
- C: 4 (via A)
- D: 3 (via A→B)
```

## Key Points

✓ Works with **non-negative weights** only
✓ **Greedy algorithm** (picks best option at each step)
✓ Time complexity: **O(E log V)** with min-heap
✓ Used in GPS, networking, routing

## Simple Steps
1. Initialize distances
2. Use a priority queue to always process nearest unvisited node
3. Update neighbors' distances
4. Repeat until done

Would you like me to explain any specific part or show code?
  [model: anthropic/claude-haiku-4-5 | in=56 out=328 total=384]

You: any example of companeis using it
  [classifier verdict: COMPLEX -> anthropic/claude-haiku-4-5]
Assistant: # Companies Using Dijkstra's Algorithm

## **Navigation & Maps**
- **Google Maps** - Route optimization, shortest path between locations
- **Apple Maps** - GPS navigation
- **Uber/Lyft** - Finding fastest routes for drivers

## **Social Networks**
- **Facebook** - Finding shortest connection between users
- **LinkedIn** - Degree of separation between profiles

## **Telecommunications**
- **Cisco, AT&T, Verizon** - Network routing protocols (OSPF - Open Shortest Path First)
- **Internet Service Providers** - Optimizing data packet routes

## **Gaming**
- **Unreal Engine, Unity** - NPC pathfinding (AI movement)
- **Multiplayer games** - Finding optimal routes for characters

## **Robotics & Drones**
- **Boston Dynamics, DJI** - Path planning for autonomous robots
- **Self-driving cars** - Route optimization

## **E-commerce & Logistics**
- **Amazon, FedEx, DHL** - Delivery route optimization
- **Flipkart, Walmart** - Warehouse to customer routing

## **Aviation**
- **Airlines** - Flight route optimization
- **Air traffic control** - Efficient flight paths

## **Financial Networks**
- **Banks** - Money transfer routing
- **Payment processors** - Optimal transaction paths

---

**Real-world impact:** These algorithms save billions in fuel costs, time, and resources annually!
  [model: anthropic/claude-haiku-4-5 | in=394 out=335 total=729]