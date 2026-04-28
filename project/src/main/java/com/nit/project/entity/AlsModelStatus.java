package com.nit.project.entity;

import java.time.LocalDateTime;

public class AlsModelStatus {
    private Integer id;
    private String status;
    private LocalDateTime lastRunTime;
    private Integer userCoverage;
    private Integer matrixSize;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public String getStatus() {
        return status;
    }

    public void setStatus(String status) {
        this.status = status;
    }

    public LocalDateTime getLastRunTime() {
        return lastRunTime;
    }

    public void setLastRunTime(LocalDateTime lastRunTime) {
        this.lastRunTime = lastRunTime;
    }

    public Integer getUserCoverage() {
        return userCoverage;
    }

    public void setUserCoverage(Integer userCoverage) {
        this.userCoverage = userCoverage;
    }

    public Integer getMatrixSize() {
        return matrixSize;
    }

    public void setMatrixSize(Integer matrixSize) {
        this.matrixSize = matrixSize;
    }

    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public void setCreatedAt(LocalDateTime createdAt) {
        this.createdAt = createdAt;
    }

    public LocalDateTime getUpdatedAt() {
        return updatedAt;
    }

    public void setUpdatedAt(LocalDateTime updatedAt) {
        this.updatedAt = updatedAt;
    }
}