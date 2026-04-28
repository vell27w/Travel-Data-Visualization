package com.nit.project.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.core.userdetails.UserDetailsService;

@Configuration
public class NoopUserDetailsConfig {

    @Bean
    public UserDetailsService noopUserDetailsService() {
        // 返回一个空的 UserDetailsService，禁用 Spring Security 的默认自动配置
        return username -> null;
    }
}
