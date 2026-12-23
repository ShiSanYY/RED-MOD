#pragma once
#include "parc_engine.h"
#include <filesystem>
namespace Unlock {
using Path=std::filesystem::path;
struct Row {uint32_t character;uint64_t number;};
std::vector<uint8_t> Read(const Path&);
Path LastBackup(const Path&);
Path RestoreBackup(const Path&,const Path&);
std::vector<Row> Rows(const ParcEngine::SaveTree&);
bool CanRepairDragon(const ParcEngine::SaveTree&);
struct Session {
 Path path;std::vector<uint8_t> source;ParcEngine::SaveTree tree;bool dirty=false;
 void Open(const Path&);
 bool AddDragon();
 bool RepairDragon();
 Path Save(bool backup);
};
}
