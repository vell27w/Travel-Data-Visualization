package com.nit.project.controller;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import jakarta.servlet.http.HttpServletRequest;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/trip")
@CrossOrigin(origins = "*")
public class TripPlanController {

    @PostMapping("/plan")
    public ResponseEntity<Map<String, Object>> planTrip(
            @RequestBody Map<String, Object> body,
            HttpServletRequest request) {

        Map<String, Object> result = new HashMap<>();

        String preference = (String) body.get("preference");
        if (preference == null || preference.trim().isEmpty()) {
            result.put("code", 400);
            result.put("message", "请输入出行需求");
            return ResponseEntity.ok(result);
        }

        // 获取用户ID（从token或请求体）
        Integer userId = null;
        if (body.get("userId") != null) {
            userId = ((Number) body.get("userId")).intValue();
        }

        try {
            // 调用 Python 脚本
            String userDir = System.getProperty("user.dir");
            java.io.File scriptFile = new java.io.File(userDir, "../recommendation/llm_trip_planner.py").getCanonicalFile();
            String scriptPath = scriptFile.getAbsolutePath();
            String pythonExe = System.getProperty("python.executable", "python");

            // 验证脚本存在
            if (!scriptFile.exists()) {
                result.put("code", 500);
                result.put("message", "脚本文件不存在: " + scriptPath);
                return ResponseEntity.ok(result);
            }

            String[] cmd;
            if (userId != null) {
                cmd = new String[]{pythonExe, "-u", scriptPath, preference, String.valueOf(userId)};
            } else {
                cmd = new String[]{pythonExe, "-u", scriptPath, preference};
            }

            ProcessBuilder pb = new ProcessBuilder();
            pb.command(java.util.Arrays.asList(cmd));
            Map<String, String> env = pb.environment();
            env.put("PYTHONIOENCODING", "utf-8");
            // 传递 Qwen API Key 给子进程
            String qwenKey = System.getenv("QWEN_API_KEY");
            if (qwenKey != null) {
                env.put("QWEN_API_KEY", qwenKey);
            }
            pb.redirectErrorStream(true);
            pb.directory(new java.io.File(userDir).getParentFile());
            Process process = pb.start();

            // 读取输出（使用 UTF-8），跳过所有日志行，只取 JSON 内容
            StringBuilder output = new StringBuilder();
            try (BufferedReader br = new BufferedReader(
                    new InputStreamReader(process.getInputStream(), java.nio.charset.StandardCharsets.UTF_8))) {
                String line;
                while ((line = br.readLine()) != null) {
                    // 跳过日志行（日志以日期时间戳开头，如 "2026-04-22 14:56:45,761 - ..."）
                    if (line.matches("^\\d{4}-\\d{2}-\\d{2}[T ].*")) {
                        continue;
                    }
                    output.append(line);
                }
            }

            int exitCode = process.waitFor();

            if (exitCode != 0) {
                result.put("code", 500);
                result.put("message", "AI 服务调用失败");
                return ResponseEntity.ok(result);
            }

            // 解析 Python 返回的 JSON
            com.fasterxml.jackson.databind.ObjectMapper mapper =
                    new com.fasterxml.jackson.databind.ObjectMapper();
            Map<String, Object> planResult = mapper.readValue(
                    output.toString(), Map.class);

            // Python 返回 success: false 时，将错误信息传给前端
            if (Boolean.FALSE.equals(planResult.get("success"))) {
                result.put("code", 500);
                result.put("message", planResult.getOrDefault("message", "生成失败"));
                return ResponseEntity.ok(result);
            }

            result.put("code", 200);
            result.put("data", planResult.get("data"));
            result.put("message", planResult.get("message"));

        } catch (Exception e) {
            e.printStackTrace();
            result.put("code", 500);
            result.put("message", "服务异常: " + e.getMessage());
        }

        return ResponseEntity.ok(result);
    }
}