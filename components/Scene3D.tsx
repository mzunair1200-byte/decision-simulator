"use client";
// 3D background: a wireframe "decision core" surrounded by orbiting particles.
// `risk` (0-100) drives the colour, spin speed and how much the core wobbles,
// `thinking` makes everything spin faster while the AI is working.
import { useMemo, useRef } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";

interface SceneProps {
  risk: number | null; // null = no result yet (neutral blue)
  thinking: boolean;
}

function riskColor(risk: number | null): THREE.Color {
  if (risk === null) return new THREE.Color("#6366f1");
  // green (low) -> amber -> red (high)
  const c = new THREE.Color();
  c.setHSL((1 - risk / 100) * 0.36, 0.85, 0.58);
  return c;
}

function Core({ risk, thinking }: SceneProps) {
  const group = useRef<THREE.Group>(null);
  const mat = useRef<THREE.MeshBasicMaterial>(null);
  const inner = useRef<THREE.Mesh>(null);
  const target = useMemo(() => riskColor(risk), [risk]);
  const speed = useRef(0.15);
  // On wide screens park the core in the empty right-hand side so cards don't hide it
  const baseX = useThree((s) => (s.viewport.width > 9 ? 3.6 : 0));

  useFrame((state, dt) => {
    const t = state.clock.elapsedTime;
    const wantSpeed = thinking ? 1.6 : 0.15 + (risk ?? 0) / 400;
    speed.current += (wantSpeed - speed.current) * Math.min(1, dt * 2); // ease
    if (group.current) {
      group.current.rotation.y += dt * speed.current;
      group.current.rotation.x += dt * speed.current * 0.5;
      // gentle follow of the mouse for depth
      group.current.position.x += (baseX + state.pointer.x * 0.6 - group.current.position.x) * dt * 2;
      group.current.position.y += (state.pointer.y * 0.4 - group.current.position.y) * dt * 2;
      const wobble = 1 + Math.sin(t * (thinking ? 6 : 1.2)) * (0.03 + (risk ?? 20) / 1500);
      group.current.scale.setScalar(wobble);
    }
    if (inner.current) inner.current.rotation.z -= dt * speed.current * 1.5;
    mat.current?.color.lerp(target, Math.min(1, dt * 3));
  });

  return (
    <group ref={group}>
      <mesh>
        <icosahedronGeometry args={[1.7, 1]} />
        <meshBasicMaterial ref={mat} wireframe transparent opacity={0.55} color="#6366f1" />
      </mesh>
      <mesh ref={inner}>
        <octahedronGeometry args={[0.9, 0]} />
        <meshBasicMaterial wireframe transparent opacity={0.35} color="#ffffff" />
      </mesh>
    </group>
  );
}

function Particles({ risk, thinking }: SceneProps) {
  const points = useRef<THREE.Points>(null);
  const mat = useRef<THREE.PointsMaterial>(null);
  const target = useMemo(() => riskColor(risk), [risk]);
  const positions = useMemo(() => {
    const n = 900;
    const arr = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      // random point on a thick shell around the core
      const r = 3 + Math.random() * 6;
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      arr[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      arr[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
      arr[i * 3 + 2] = r * Math.cos(phi);
    }
    return arr;
  }, []);

  useFrame((_, dt) => {
    if (points.current) points.current.rotation.y += dt * (thinking ? 0.6 : 0.04);
    mat.current?.color.lerp(target, Math.min(1, dt * 3));
  });

  return (
    <points ref={points}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
      </bufferGeometry>
      <pointsMaterial ref={mat} size={0.035} sizeAttenuation transparent opacity={0.8} color="#6366f1" depthWrite={false} />
    </points>
  );
}

export default function Scene3D(props: SceneProps) {
  return (
    <Canvas
      camera={{ position: [0, 0, 7], fov: 55 }}
      dpr={[1, 1.5]}
      gl={{ antialias: true, alpha: true, powerPreference: "low-power" }}
      style={{ position: "fixed", inset: 0, zIndex: 0, pointerEvents: "none" }}
      // pointer events are disabled on the canvas, so listen on the window instead
      eventSource={typeof document !== "undefined" ? document.body : undefined}
    >
      <Core {...props} />
      <Particles {...props} />
    </Canvas>
  );
}
